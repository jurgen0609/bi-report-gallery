"""Mide el contraste WCAG de cada par de color que declara el design system de un reporte.

Entradas  : ``reportes/<reporte>/diseno/tokens.json`` (DTCG), con los modos en ``color`` y los
            pares en ``$extensions.galeria.pares``; los ``.tmdl``, ``.json`` y ``.svg`` del
            PBIP.
Salidas   : ``reportes/<reporte>/qa/contraste.md`` con una fila por par y modo y la cobertura de
            los colores del PBIP; código de salida 1 si un par no cumple o un color no es token.
Ejecución : ``.venv/Scripts/python -m herramientas.medir_contraste --reporte <reporte>``.
"""

import argparse
import json
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

RAIZ = Path(__file__).resolve().parents[1]
EXTENSIONES_PBIP = {".tmdl", ".json", ".svg"}
CARPETA_CACHE_PBIP = ".pbi"
# Color literal en DAX, CSS, JSON o SVG: hex de 3, 4, 6 u 8 dígitos, o una función rgb y hsl.
# Se excluye la entidad HTML numérica (``&#9662;``), que no es un color.
PATRON_COLOR_LITERAL = re.compile(
    r"(?<!&)#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{3,4})\b|(?:rgba?|hsla?)\([^)]*\)",
    re.IGNORECASE,
)
# Colores que un PBIP pinta sin ser token, porque no llevan texto ni marcan un dato.
COLORES_SIN_ROL = {
    "#FFFFFF00": "transparente: relleno de botones y formas sin color",
    "rgba(0,0,0,0.16)": "sombra de un panel flotante, sin texto encima",
}
LIMITES_MEDICION = [
    "",
    "## Límites de la medición",
    "",
    "- Se miden los pares declarados en los tokens. Un token pintado sobre un fondo que no",
    "  está en la lista no se mide.",
    "- No se mide lo que Power BI pinta solo, sin un color del reporte: resaltados, menús",
    "  contextuales, encabezado de visuales, tooltips por defecto y barras de desplazamiento.",
]
# WCAG 2.2: 4,5 para texto normal (1.4.3) y 3 para objetos gráficos y bordes (1.4.11).
MINIMO_TEXTO = 4.5
MINIMO_GRAFICO = 3.0
MINIMOS = {"texto": MINIMO_TEXTO, "grafico": MINIMO_GRAFICO}
# Un color es #RRGGBB, o #RRGGBBAA si es un tenue translúcido.
PATRON_COLOR = re.compile(r"#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?")
LARGO_OPACO = 7
CANAL_MAXIMO = 255
# Luminancia relativa de sRGB: umbral y divisores de la conversión a lineal (WCAG 2.2).
UMBRAL_LINEAL = 0.04045
DIVISOR_LINEAL = 12.92
DESPLAZAMIENTO_GAMMA = 0.055
EXPONENTE_GAMMA = 2.4
PESOS_RGB = (0.2126, 0.7152, 0.0722)
DESPLAZAMIENTO_CONTRASTE = 0.05

logger = logging.getLogger(__name__)


class Par(NamedTuple):
    """Par de color declarado en los tokens.

    Attributes:
        frente: rol del texto o la marca.
        fondo: rol opaco, o (tenue, base) que se compone antes de medir.
        tipo: ``texto`` o ``grafico``, que fija el mínimo.
        uso: dónde aparece.
    """

    frente: str
    fondo: str | tuple[str, str]
    tipo: str
    uso: str


@dataclass(frozen=True)
class ResultadoPar:
    """Contraste medido de un par de roles en un modo."""

    modo: str
    rol_frente: str
    rol_fondo: str
    color_frente: str
    color_fondo: str
    razon: float
    minimo: float
    uso: str

    @property
    def cumple(self) -> bool:
        """Indica si el par alcanza su mínimo."""
        return self.razon >= self.minimo


class Cobertura(NamedTuple):
    """Colores literales del PBIP comparados con los tokens.

    Attributes:
        literales: cantidad de colores distintos que aparecen en el PBIP.
        sin_rol: los de ``COLORES_SIN_ROL`` que aparecen.
        sin_token: por color que no es token ni está en ``COLORES_SIN_ROL``, los archivos donde
            aparece.
    """

    literales: int
    sin_rol: list[str]
    sin_token: dict[str, list[str]]


def extraer_colores(tokens: dict) -> dict[str, dict[str, str]]:
    """Extrae los colores de cada modo de unos tokens ya leídos.

    Args:
        tokens: contenido de un archivo DTCG del design system.

    Returns:
        Por modo, el hex de cada rol de color.

    Raises:
        KeyError: si no declaran ``color``.
        ValueError: si un color no es un hex de 6 u 8 dígitos.
    """
    colores = {}
    for modo in (m for m in tokens["color"] if not m.startswith("$")):
        roles = {
            rol: nodo["$value"]
            for rol, nodo in tokens["color"][modo].items()
            if not rol.startswith("$")
        }
        for rol, valor in roles.items():
            if not (isinstance(valor, str) and PATRON_COLOR.fullmatch(valor)):
                raise ValueError(f"Color inválido en color.{modo}.{rol}: {valor}")
        colores[modo] = roles
    return colores


def leer_colores(ruta_tokens: Path) -> dict[str, dict[str, str]]:
    """Lee los colores de cada modo desde el archivo de tokens.

    Args:
        ruta_tokens: archivo DTCG del design system.

    Returns:
        Por modo, el hex de cada rol de color.

    Raises:
        KeyError: si el archivo no declara ``color``.
        ValueError: si un color no es un hex de 6 u 8 dígitos.
    """
    return extraer_colores(json.loads(ruta_tokens.read_text(encoding="utf-8")))


def extraer_pares(tokens: dict, origen: str) -> list[Par]:
    """Extrae los pares que declaran unos tokens ya leídos.

    Args:
        tokens: contenido de un archivo DTCG del design system.
        origen: nombre del archivo, para el mensaje de error.

    Returns:
        Un par por elemento de ``$extensions.galeria.pares``.

    Raises:
        ValueError: si no hay pares o uno declara un tipo que no existe.
    """
    declarados = tokens.get("$extensions", {}).get("galeria", {}).get("pares", [])
    if not declarados:
        raise ValueError(f"Pares inválidos en {origen}: no hay ninguno declarado")
    pares = []
    for par in declarados:
        if par["tipo"] not in MINIMOS:
            raise ValueError(f"Tipo inválido en el par {par['frente']}: {par['tipo']}")
        fondo = par["fondo"] if isinstance(par["fondo"], str) else tuple(par["fondo"])
        pares.append(Par(par["frente"], fondo, par["tipo"], par["uso"]))
    return pares


def leer_pares(ruta_tokens: Path) -> list[Par]:
    """Lee los pares que el reporte usa.

    Args:
        ruta_tokens: archivo DTCG del design system.

    Returns:
        Un par por elemento de ``$extensions.galeria.pares``.

    Raises:
        ValueError: si no hay pares o uno declara un tipo que no existe.
    """
    tokens = json.loads(ruta_tokens.read_text(encoding="utf-8"))
    return extraer_pares(tokens, ruta_tokens.name)


def componer_sobre(color_tenue: str, color_base: str) -> str:
    """Compone un color translúcido sobre un fondo opaco, como lo pinta el navegador.

    Args:
        color_tenue: color como ``#RRGGBBAA``.
        color_base: fondo opaco como ``#RRGGBB``.

    Returns:
        El color resultante como ``#RRGGBB``.
    """
    alfa = int(color_tenue[7:9], 16) / CANAL_MAXIMO
    canales = [
        round(
            alfa * int(color_tenue[indice : indice + 2], 16)
            + (1 - alfa) * int(color_base[indice : indice + 2], 16)
        )
        for indice in (1, 3, 5)
    ]
    return "#" + "".join(f"{canal:02X}" for canal in canales)


def resolver_fondo(colores_modo: dict[str, str], fondo: str | tuple[str, str]) -> tuple[str, str]:
    """Devuelve el nombre y el color opaco del fondo de un par.

    Args:
        colores_modo: el hex de cada rol de un modo.
        fondo: un rol opaco, o un par (tenue, base) que se compone antes de medir.

    Returns:
        El nombre para el reporte y el color como ``#RRGGBB``.

    Raises:
        ValueError: si un fondo translúcido no declara su base, o si la base no es opaca.
    """
    if isinstance(fondo, tuple):
        tenue, base = fondo
        if len(colores_modo[base]) != LARGO_OPACO:
            raise ValueError(f"Fondo inválido en el par: la base {base} no es opaca")
        return f"{tenue} sobre {base}", componer_sobre(colores_modo[tenue], colores_modo[base])
    if len(colores_modo[fondo]) != LARGO_OPACO:
        raise ValueError(f"Fondo inválido en el par: {fondo} es translúcido y no declara su base")
    return fondo, colores_modo[fondo]


def normalizar_color(literal: str) -> str:
    """Escribe un color literal de una sola forma: hex en mayúsculas y funciones sin espacios.

    Args:
        literal: el color como aparece en el archivo.

    Returns:
        El color normalizado.
    """
    if literal.startswith("#"):
        return literal.upper()
    return re.sub(r"\s+", "", literal).lower()


def buscar_colores_sin_token(
    carpeta: Path, colores: dict[str, dict[str, str]], sombras: Sequence[str] = ()
) -> Cobertura:
    """Busca los colores literales del PBIP que no son token de ningún modo.

    Args:
        carpeta: carpeta del PBIP; se salta la caché ``.pbi/``.
        colores: por modo, el hex de cada rol, de ``leer_colores``.
        sombras: color opaco de cada sombra que declaran los tokens: el tema la pinta sin alfa.

    Returns:
        La cobertura: cuántos colores hay, cuáles no tienen rol y cuáles no son token.
    """
    tokens = {normalizar_color(color) for roles in colores.values() for color in roles.values()}
    tokens |= {normalizar_color(color) for color in sombras}
    archivos_por_color: dict[str, set[str]] = {}
    for ruta in sorted(carpeta.rglob("*")):
        if ruta.suffix not in EXTENSIONES_PBIP or CARPETA_CACHE_PBIP in ruta.parts:
            continue
        texto = ruta.read_text(encoding="utf-8")
        for literal in PATRON_COLOR_LITERAL.findall(texto):
            color = normalizar_color(literal)
            archivos_por_color.setdefault(color, set()).add(ruta.relative_to(carpeta).as_posix())
    sin_token = {
        color: sorted(archivos)
        for color, archivos in sorted(archivos_por_color.items())
        if color not in tokens and color not in COLORES_SIN_ROL
    }
    sin_rol = [color for color in COLORES_SIN_ROL if color in archivos_por_color]
    return Cobertura(len(archivos_por_color), sin_rol, sin_token)


def calcular_luminancia(color_hex: str) -> float:
    """Calcula la luminancia relativa de un color sRGB.

    Args:
        color_hex: color como ``#RRGGBB``.

    Returns:
        La luminancia entre 0 (negro) y 1 (blanco).
    """
    canales = [int(color_hex[indice : indice + 2], 16) / 255 for indice in (1, 3, 5)]
    lineales = [
        canal / DIVISOR_LINEAL
        if canal <= UMBRAL_LINEAL
        else ((canal + DESPLAZAMIENTO_GAMMA) / (1 + DESPLAZAMIENTO_GAMMA)) ** EXPONENTE_GAMMA
        for canal in canales
    ]
    return sum(peso * canal for peso, canal in zip(PESOS_RGB, lineales, strict=True))


def calcular_razon_contraste(color_a: str, color_b: str) -> float:
    """Calcula la razón de contraste WCAG entre dos colores, en cualquier orden.

    Args:
        color_a: primer color como ``#RRGGBB``.
        color_b: segundo color como ``#RRGGBB``.

    Returns:
        La razón, entre 1 y 21.
    """
    claro, oscuro = sorted(
        (calcular_luminancia(color_a), calcular_luminancia(color_b)), reverse=True
    )
    return (claro + DESPLAZAMIENTO_CONTRASTE) / (oscuro + DESPLAZAMIENTO_CONTRASTE)


def evaluar_pares(colores: dict[str, dict[str, str]], pares: Sequence[Par]) -> list[ResultadoPar]:
    """Mide cada par declarado en cada modo.

    Args:
        colores: por modo, el hex de cada rol, de ``leer_colores``.
        pares: pares declarados, de ``leer_pares``.

    Returns:
        Un resultado por par y modo.

    Raises:
        KeyError: si un par nombra un rol que el modo no declara.
        ValueError: si un fondo translúcido no declara una base opaca.
    """
    resultados = []
    for modo, roles in colores.items():
        for par in pares:
            frente = roles[par.frente]
            rol_fondo, fondo = resolver_fondo(roles, par.fondo)
            razon = calcular_razon_contraste(frente, fondo)
            resultados.append(
                ResultadoPar(
                    modo, par.frente, rol_fondo, frente, fondo, razon, MINIMOS[par.tipo], par.uso
                )
            )
    return resultados


def armar_reporte(resultados: list[ResultadoPar], cobertura: Cobertura) -> str:
    """Arma el reporte de contraste en Markdown.

    Args:
        resultados: los pares medidos.
        cobertura: los colores literales del PBIP comparados con los tokens.

    Returns:
        El reporte: una fila por par y modo, el total que no cumple, la cobertura y los límites.
    """
    fallas = sum(not resultado.cumple for resultado in resultados)
    lineas = [
        "# Contraste del design system",
        "",
        "Generado por `herramientas/medir_contraste.py` desde `diseno/tokens.json` del reporte.",
        f"Mínimos de WCAG 2.2: {MINIMO_TEXTO} para texto (1.4.3) y {MINIMO_GRAFICO} para",
        "gráficos y bordes (1.4.11).",
        "",
        f"Resultado: **{'cumple' if fallas == 0 else f'{fallas} par(es) bajo su mínimo'}**.",
        "",
        "| Modo | Frente | Fondo | Colores | Razón | Mínimo | Resultado | Uso |",
        "|---|---|---|---|---|---|---|---|",
    ]
    lineas += [
        f"| {r.modo} | `{r.rol_frente}` | `{r.rol_fondo}` "
        f"| {r.color_frente} sobre {r.color_fondo} | {r.razon:.2f} | {r.minimo} "
        f"| {'AA' if r.cumple else 'no cumple'} | {r.uso} |"
        for r in resultados
    ]
    return "\n".join(lineas + armar_cobertura(cobertura) + LIMITES_MEDICION) + "\n"


def armar_cobertura(cobertura: Cobertura) -> list[str]:
    """Arma la sección del reporte que compara los colores del PBIP con los tokens.

    Args:
        cobertura: el resultado de ``buscar_colores_sin_token``.

    Returns:
        Las líneas de la sección.
    """
    lineas = [
        "",
        "## Cobertura",
        "",
        f"El PBIP (`.tmdl`, `.json` y `.svg`, sin `.pbi/`) usa {cobertura.literales} colores",
        "distintos. Todo color que no es token tiene que estar en la lista de colores sin rol:",
        "",
        "| Color | Por qué no es token |",
        "|---|---|",
    ]
    lineas += [f"| `{color}` | {COLORES_SIN_ROL[color]} |" for color in cobertura.sin_rol]
    if cobertura.sin_token:
        lineas += ["", f"**{len(cobertura.sin_token)} color(es) sin token ni rol:**", ""]
        lineas += [
            f"- `{color}`: {', '.join(archivos)}"
            for color, archivos in cobertura.sin_token.items()
        ]
    else:
        lineas += ["", "Ningún otro color: los pares medidos son los colores que se pintan."]
    return lineas


def medir_reporte(carpeta: Path) -> tuple[str, list[str]]:
    """Mide un reporte completo.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        El Markdown del contraste y un problema por par que no cumple o color sin token.
    """
    ruta_tokens = carpeta / "diseno" / "tokens.json"
    colores = leer_colores(ruta_tokens)
    resultados = evaluar_pares(colores, leer_pares(ruta_tokens))
    tokens = json.loads(ruta_tokens.read_text(encoding="utf-8"))
    elevacion = tokens.get("elevacion")
    sombras = [elevacion["color"]["$value"][:LARGO_OPACO]] if elevacion else []
    cobertura = buscar_colores_sin_token(carpeta / "pbip", colores, sombras)
    problemas = [
        f"{r.modo}: {r.rol_frente} sobre {r.rol_fondo} da {r.razon:.2f} y pide {r.minimo}"
        for r in resultados
        if not r.cumple
    ]
    problemas += [
        f"{color} sin token en {archivos[0]}" for color, archivos in cobertura.sin_token.items()
    ]
    return armar_reporte(resultados, cobertura), problemas


def main(argumentos: list[str] | None = None) -> int:
    """Mide el contraste de un reporte y escribe su evidencia.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 si todo cumple, 1 si no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpeta = RAIZ / "reportes" / opciones.reporte
    texto, problemas = medir_reporte(carpeta)
    salida = carpeta / "qa" / "contraste.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    # newline vacío no traduce los saltos: la evidencia queda en LF también en Windows.
    salida.write_text(texto, encoding="utf-8", newline="")
    for problema in problemas:
        logger.warning(problema)
    logger.info("Medido el contraste de %s con %d problemas", opciones.reporte, len(problemas))
    return 1 if problemas else 0


if __name__ == "__main__":
    raise SystemExit(main())
