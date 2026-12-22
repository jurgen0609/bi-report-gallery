"""Compone los tokens de cada reporte y de cada nivel desde sus capas: base, nivel, marca y estilo.

Entradas  : ``diseno/base/tokens.json``, ``diseno/<nivel>/capa.json``,
            ``diseno/marcas/<marca>/marca.json`` y el ``estilo.json`` de cada destino.
Salidas   : ``reportes/<reporte>/diseno/tokens.json`` y ``diseno/<nivel>/tokens.json`` (DTCG),
            derivados de las capas: no se editan a mano.
Ejecución : ``.venv/Scripts/python -m herramientas.componer_tokens``; determinista y
            reejecutable. No escribe ningún archivo si un par no da AA; sale con 0 o 1.
"""

import argparse
import json
import logging
import re
from pathlib import Path
from typing import Any

from herramientas.medir_contraste import evaluar_pares, extraer_colores, extraer_pares

RAIZ = Path(__file__).resolve().parents[1]
RUTA_BASE = "diseno/base/tokens.json"
PATRONES_ESTILO = ("diseno/*/estilo.json", "reportes/*/diseno/estilo.json")
PATRONES_TOKENS = ("diseno/*/tokens.json", "reportes/*/diseno/tokens.json")
# La base no es un destino: sus tokens son una capa, no un derivado.
CARPETA_BASE = "base"
# Secciones que la base y el nivel aportan; el resto de cada archivo describe la capa.
SECCIONES_COMUNES = ("dimension", "tipo")
# Superficie de un reporte que todavía no se rediseña: no suma los tokens del sistema nuevo.
SUPERFICIE_VIGENTE = "vigente"
# Forma del riel de páginas en un reporte rediseñado; el ancho es el valor por defecto.
RIEL_ANCHO = "ancho"
RIEL_COMPACTO = "compacto"
# Compacto con un ícono por página y la cabecera con el nombre de la página y el del reporte.
RIEL_ICONOS = "iconos"
# Ancho, con los filtros dentro, un ícono por página y la misma cabecera.
RIEL_ANCHO_ICONOS = "ancho-iconos"
RIELES = (RIEL_ANCHO, RIEL_COMPACTO, RIEL_ICONOS, RIEL_ANCHO_ICONOS)
# Valor de ``$extensions.marca.estados`` de una marca que toma los colores de estado de la base.
ESTADOS_DE_LA_BASE = "base"
PATRON_ALIAS = re.compile(r"^\{(?P<grupo>\w+)\.(?P<nombre>\w+)\}$")
PATRON_ALIAS_COLOR = re.compile(r"^\{color\.(?P<modo>\w+)\.(?P<rol>\w+)\}$")

logger = logging.getLogger(__name__)


def leer_json(ruta: Path) -> dict[str, Any]:
    """Lee un archivo JSON de una capa.

    Args:
        ruta: el archivo.

    Returns:
        Su contenido.

    Raises:
        ValueError: si el archivo no existe.
    """
    if not ruta.is_file():
        raise ValueError(f"Capa inválida: falta {ruta.parent.name}/{ruta.name}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def fusionar(anterior: dict[str, Any], capa: dict[str, Any]) -> dict[str, Any]:
    """Une dos capas: la segunda manda y cada clave conserva el lugar donde apareció primero.

    Args:
        anterior: lo acumulado.
        capa: la capa que se suma.

    Returns:
        Un diccionario nuevo; los dos de entrada no cambian.
    """
    resultado = dict(anterior)
    for clave, valor in capa.items():
        previo = resultado.get(clave)
        es_grupo = isinstance(previo, dict) and isinstance(valor, dict)
        resultado[clave] = fusionar(previo, valor) if es_grupo else valor
    return resultado


def resolver_alias(nodo: Any, grupos: dict[str, Any]) -> Any:
    """Reemplaza cada alias DTCG, como ``{radios.suave}``, por el valor que nombra.

    Args:
        nodo: un token o un grupo de tokens.
        grupos: los grupos de la base a los que un alias puede apuntar.

    Returns:
        El nodo con los valores literales.

    Raises:
        KeyError: si el alias nombra un grupo o un token que la base no tiene.
    """
    if isinstance(nodo, dict):
        return {clave: resolver_alias(valor, grupos) for clave, valor in nodo.items()}
    if isinstance(nodo, str) and (alias := PATRON_ALIAS.match(nodo)):
        return grupos[alias["grupo"]][alias["nombre"]]["$value"]
    return nodo


def resolver_alias_color(roles: dict[str, Any], modo: str) -> dict[str, Any]:
    """Reemplaza cada alias de color, como ``{color.claro.accion}``, por el hex del rol que nombra.

    Args:
        roles: los tokens de color de un modo, por rol.
        modo: ``claro`` u ``oscuro``.

    Returns:
        Los roles con el hex literal.

    Raises:
        ValueError: si el alias apunta a otro modo, a un rol que no existe o a otro alias.
    """
    resueltos = {}
    for rol, token in roles.items():
        valor = token["$value"]
        if not valor.startswith("{"):
            resueltos[rol] = token
            continue
        alias = PATRON_ALIAS_COLOR.match(valor)
        if not alias or alias["modo"] != modo or alias["rol"] not in roles:
            raise ValueError(f"Marca inválida: el alias de {rol} apunta a un rol que no existe")
        destino = roles[alias["rol"]]["$value"]
        # Un solo nivel: con cadenas, el color de un rol dejaría de vivir en un solo lugar visible.
        if destino.startswith("{"):
            raise ValueError(f"Marca inválida: el alias de {rol} apunta a otro alias")
        resueltos[rol] = {**token, "$value": destino}
    return resueltos


def armar_color(
    marca: dict[str, Any], estados: dict[str, Any], modo: str
) -> dict[str, dict[str, Any] | str]:
    """Arma el grupo de color del modo que pide el estilo.

    Args:
        marca: contenido de ``marca.json``.
        estados: por modo, los colores de estado de la base.
        modo: ``claro`` u ``oscuro``.

    Returns:
        El grupo ``color`` con un solo modo.

    Raises:
        ValueError: si la marca no tiene ese modo o redeclara un color de estado de la base.
    """
    declarado = marca["color"]
    if modo not in declarado:
        raise ValueError(f"Estilo inválido: la marca no tiene el modo {modo}")
    roles = dict(declarado[modo])
    if marca["$extensions"].get("marca", {}).get("estados") == ESTADOS_DE_LA_BASE:
        repetidos = sorted(roles.keys() & estados[modo].keys())
        if repetidos:
            raise ValueError(f"Marca inválida: los estados son de la base: {', '.join(repetidos)}")
        roles.update(estados[modo])
    return {"$type": declarado["$type"], modo: resolver_alias_color(roles, modo)}


def componer(raiz: Path, carpeta: Path) -> dict[str, Any]:
    """Compone los tokens de un destino desde las capas que declara su ``estilo.json``.

    Args:
        raiz: raíz del repo.
        carpeta: la carpeta que tiene el ``estilo.json``.

    Returns:
        Los tokens DTCG del destino.

    Raises:
        KeyError: si falta una clave en el estilo o en una capa.
        ValueError: si falta un archivo o la dirección de arte es inválida.
    """
    return componer_estilo(raiz, leer_json(carpeta / "estilo.json"))


def componer_estilo(raiz: Path, estilo: dict[str, Any]) -> dict[str, Any]:
    """Compone los tokens que pide un estilo: nivel, marca y dirección de arte.

    Args:
        raiz: raíz del repo.
        estilo: el contenido de un ``estilo.json``.

    Returns:
        Los tokens DTCG.

    Raises:
        KeyError: si falta una clave en el estilo o en una capa.
        ValueError: si falta un archivo, el modo, la superficie, el radio o el riel no existen o
            la marca redeclara un estado.
    """
    base = leer_json(raiz / RUTA_BASE)
    nivel = leer_json(raiz / "diseno" / estilo["nivel"] / "capa.json")
    marca = leer_json(raiz / "diseno" / "marcas" / estilo["marca"] / "marca.json")
    sistema = base["$extensions"]["vitrina"]
    tokens: dict[str, Any] = {}
    for capa in (base, nivel):
        tokens = fusionar(tokens, {clave: capa[clave] for clave in SECCIONES_COMUNES})
    superficie = estilo["direccion"]["superficie"]
    if superficie != SUPERFICIE_VIGENTE:
        if superficie not in sistema["superficies"]:
            raise ValueError(f"Estilo inválido: superficie {superficie} no está en la base")
        tokens = fusionar(tokens, sistema["rediseno"])
        tokens = fusionar(tokens, sistema["superficies"][superficie])
    radio = estilo["direccion"].get("radio")
    if radio is not None:
        if radio not in sistema["radios"]:
            raise ValueError(f"Estilo inválido: radio {radio} no está en la base")
        tokens = fusionar(tokens, {"dimension": {"radio": {"$value": f"{{radios.{radio}}}"}}})
    galeria = dict(marca["$extensions"]["galeria"])
    if superficie != SUPERFICIE_VIGENTE:
        # El generador del tema y el de componentes deciden el borde y la sombra por la superficie.
        galeria["superficie"] = superficie
        riel = estilo["direccion"].get("riel", RIEL_ANCHO)
        if riel not in RIELES:
            raise ValueError(f"Estilo inválido: riel {riel} no es uno de {', '.join(RIELES)}")
        if riel != RIEL_ANCHO:
            galeria["riel"] = riel
    return {
        "$description": marca["$description"],
        "color": armar_color(marca, sistema["estados"], estilo["direccion"]["modo"]),
        **resolver_alias(tokens, sistema),
        "$extensions": {"galeria": galeria},
    }


def serializar(tokens: dict[str, Any]) -> str:
    """Escribe los tokens siempre igual: sangría de 2, tildes legibles y salto final.

    Args:
        tokens: los tokens compuestos.

    Returns:
        El texto del archivo.
    """
    return json.dumps(tokens, ensure_ascii=False, indent=2) + "\n"


def listar_destinos(raiz: Path) -> list[Path]:
    """Lista las carpetas que declaran un ``estilo.json``.

    Args:
        raiz: raíz del repo.

    Returns:
        Las carpetas de nivel y de reporte, en orden.
    """
    return sorted(ruta.parent for patron in PATRONES_ESTILO for ruta in raiz.glob(patron))


def revisar_derivados(raiz: Path) -> list[str]:
    """Compara cada ``tokens.json`` versionado con lo que dan sus capas.

    Args:
        raiz: raíz del repo.

    Returns:
        Un problema por derivado desactualizado o sin ``estilo.json``.

    Raises:
        KeyError: si falta una clave en un estilo o en una capa.
        ValueError: si una capa es inválida.
    """
    destinos = listar_destinos(raiz)
    problemas = []
    for carpeta in destinos:
        relativa = (carpeta / "tokens.json").relative_to(raiz).as_posix()
        ruta = carpeta / "tokens.json"
        esperado = serializar(componer(raiz, carpeta))
        if not ruta.is_file() or ruta.read_text(encoding="utf-8") != esperado:
            problemas.append(f"{relativa} desactualizado: correr herramientas.componer_tokens")
    con_tokens = {ruta.parent for patron in PATRONES_TOKENS for ruta in raiz.glob(patron)}
    for carpeta in sorted(con_tokens - set(destinos)):
        if carpeta.name != CARPETA_BASE:
            problemas.append(f"{carpeta.relative_to(raiz).as_posix()}: falta estilo.json")
    return problemas


def componer_todos(raiz: Path) -> tuple[dict[Path, str], list[str]]:
    """Compone todos los destinos y mide el contraste de cada par.

    Args:
        raiz: raíz del repo.

    Returns:
        El texto de cada ``tokens.json`` por su ruta, y un problema por par bajo su mínimo.
    """
    textos, problemas = {}, []
    for carpeta in listar_destinos(raiz):
        tokens = componer(raiz, carpeta)
        relativa = carpeta.relative_to(raiz).as_posix()
        resultados = evaluar_pares(extraer_colores(tokens), extraer_pares(tokens, relativa))
        problemas += [
            f"{relativa}: {r.rol_frente} sobre {r.rol_fondo} da {r.razon:.2f} y pide {r.minimo}"
            for r in resultados
            if not r.cumple
        ]
        textos[carpeta / "tokens.json"] = serializar(tokens)
    return textos, problemas


def main(argumentos: list[str] | None = None) -> int:
    """Compone los tokens de todos los destinos y los escribe si todos los pares dan AA.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 si escribió los derivados, 1 si algún par no cumple.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    textos, problemas = componer_todos(RAIZ)
    for problema in problemas:
        logger.warning(problema)
    if problemas:
        logger.error("No se escribió ningún derivado: %d pares bajo su mínimo", len(problemas))
        return 1
    for ruta, texto in textos.items():
        # newline vacío no traduce los saltos: el derivado queda en LF también en Windows.
        ruta.write_text(texto, encoding="utf-8", newline="")
    logger.info("Compuestos %d archivos de tokens", len(textos))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
