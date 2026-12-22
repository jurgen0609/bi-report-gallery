"""Genera desde los tokens lo que un reporte rediseñado pinta fuera del tema, y el del catálogo.

Entradas  : ``reportes/<reporte>/diseno/tokens.json`` y ``estilo.json`` de cada reporte con una
            superficie del sistema nuevo; para el catálogo, las capas de ``diseno/``.
Salidas   : por reporte, ``diseno/chrome/tema.json`` (riel de páginas),
            ``diseno/vega-config.json``, el bloque de medidas ``CO *`` de su ``Medidas.tmdl`` y
            el contenedor (fondo, borde y sombra) de cada ``visual.json`` que es una
            superficie; del catálogo, ``diseno/componentes/marcas.css``. Todo se genera y no
            se edita.
Ejecución : ``.venv/Scripts/python -m herramientas.generar_derivados``; determinista y
            reejecutable. La capa ``diseno`` del gate exige estos derivados al día.
"""

import argparse
import json
import logging
import re
import uuid
from collections.abc import Callable
from pathlib import Path

from herramientas.componer_tokens import (
    RIEL_ANCHO_ICONOS,
    RIEL_COMPACTO,
    RIEL_ICONOS,
    componer_estilo,
    leer_json,
    serializar,
)
from herramientas.generar_tema_pbi import armar_superficie, leer_pixeles

RAIZ = Path(__file__).resolve().parents[1]
RUTA_CATALOGO = "diseno/componentes/marcas.css"
AVISO_GENERADO = "Generado por herramientas/generar_derivados.py desde los tokens: no se edita."
# Marcas que muestra el catálogo, cada una con el nivel y la dirección con que se la prueba.
MARCAS_CATALOGO = {
    "plenabank": ("tactico", {"modo": "claro", "superficie": "flotante"}),
    "p1": ("tactico", {"modo": "claro", "superficie": "flotante"}),
    "brezania": ("operativo", {"modo": "oscuro", "superficie": "luz", "radio": "suave"}),
    "cuprandes": ("operativo", {"modo": "oscuro", "superficie": "luz", "radio": "suave"}),
}
PLANTILLAS_CHROME = {
    "estrategico": "estrategico",
    "tactico": "ejecutivo-84",
    "operativo": "operativo",
}
# Ranura de color del chrome con riel ancho y el rol que la pinta.
COLORES_RIEL = {
    "fondoPagina": "lienzo",
    "riel": "panel",
    "rielTexto": "tinta",
    "rielTextoSuave": "tintaSuave",
    "rielPaginaActiva": "accion",
    "rielPaginaActivaTexto": "sobreAccion",
    "rielNumeroFondo": "accionSuave",
    "rielNumeroTexto": "marcaTinta",
    "filtrosEtiqueta": "tintaSuave",
    "filtrosCajaFondo": "panel",
    "filtrosCajaTexto": "tinta",
    # El borde de un control pide 3:1: ``borde`` sobre ``panel`` no llega y ``contexto`` sí.
    "filtrosCajaBorde": "contexto",
    "pieTexto": "tintaSuave",
    "titularTexto": "tinta",
}
# Con riel compacto, el color de la marca queda para los datos: la página activa va en tinta.
COLORES_RIEL_COMPACTO = {
    "riel": "lienzo",
    "rielBorde": "borde",
    "rielPaginaActiva": "tinta",
    "rielPaginaActivaTexto": "lienzo",
    "rielNumeroFondo": "lienzo",
    "rielNumeroBorde": "contexto",
    "rielNumeroTexto": "tintaSuave",
    "monogramaFondo": "accion",
    "monogramaTexto": "sobreAccion",
}
# Con íconos, la página activa va en el color de la marca, con una barra de tinta contra el borde.
COLORES_RIEL_ICONOS = COLORES_RIEL_COMPACTO | {
    "rielPaginaActiva": "accion",
    "rielPaginaActivaTexto": "sobreAccion",
    "rielAcento": "tinta",
    "cabeceraFilete": "contexto",
}
COLORES_POR_RIEL = {
    RIEL_COMPACTO: COLORES_RIEL_COMPACTO,
    RIEL_ICONOS: COLORES_RIEL_ICONOS,
    RIEL_ANCHO_ICONOS: {"rielAcento": "tinta", "cabeceraFilete": "contexto"},
}
CABECERA_CON_FILETE = {
    "titulo": {"y": 40, "fontSize": 24, "fontWeight": 600},
    "subtitulo": {"y": 61, "fontSize": 13, "fontWeight": 400},
    "filete": {"y": 18, "h": 46},
    "gap": 24,
}
ALTO_CABECERA_PX = 92
# La línea de contexto dice período, unidad y de dónde sale el dato, junto a los filtros.
ANCHO_CONTEXTO_PX = 560
# Los botones se centran en el filete, de 18 a 64.
ALTO_CABECERA_CON_FILETE_PX = 82
ANCHO_RIEL_PX = 248
ANCHO_RIEL_COMPACTO_PX = 88
Y_FILTROS_COMPACTO_PX = 72
ICONO_AYUDA = (
    '<circle cx="12" cy="12" r="9"/>'
    '<path d="M9.6 9.4a2.5 2.5 0 1 1 3.4 2.4c-.6.3-1 .8-1 1.5v.6"/><path d="M12 17h.01"/>'
)
ICONO_RESTABLECER = '<path d="M3 4h18l-7 8.5V19l-4 2v-8.5L3 4z"/><path d="M16 15l5 5M21 15l-5 5"/>'

PATRON_VISUALES = "pbip/*.Report/definition/pages/*/visuals/*/visual.json"
PATRON_MAYUSCULA = re.compile(r"(?<!^)(?=[A-Z])")
# Un bloque CO propio empieza en esta descripción y sigue hasta el próximo objeto de la tabla.
MARCA_CO = "se genera de los tokens y no se edita."
PATRON_OBJETO = re.compile(r"^\t(///|measure |column |partition |annotation )")
REGLAS_BPA_CO = [
    "INTEGER_FORMATTING",
    "PROVIDE_FORMAT_STRING_FOR_MEASURES",
    "UNNECESSARY_MEASURES",
]
REGLA_BPA_DUPLICADA = "AVOID_DUPLICATE_MEASURES"

logger = logging.getLogger(__name__)


def leer_roles(tokens: dict) -> tuple[str, dict[str, str]]:
    """Devuelve el modo de color de unos tokens y el hex de cada rol.

    Args:
        tokens: tokens compuestos, con un solo modo.

    Returns:
        El modo y los colores por rol.
    """
    modo = next(clave for clave in tokens["color"] if not clave.startswith("$"))
    return modo, {rol: nodo["$value"] for rol, nodo in tokens["color"][modo].items()}


def armar_icono(trazo: str, color: str) -> str:
    """Arma el SVG de un ícono de botón con su color.

    Args:
        trazo: los elementos del ícono, en una caja de 24.
        color: hex del trazo.

    Returns:
        El ``<svg>`` completo.
    """
    return (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'xmlns="http://www.w3.org/2000/svg">{trazo}</svg>'
    )


def armar_tema_chrome(tokens: dict, nivel: str, ruta_tokens: str) -> dict:
    """Arma el tema del chrome con riel de páginas: referencias a los tokens, sin un hex suelto.

    Args:
        tokens: tokens compuestos del reporte.
        nivel: ``estrategico``, ``tactico`` u ``operativo``.
        ruta_tokens: ruta de los tokens desde la raíz del repo, con ``/``.

    Returns:
        El tema de ``layout-toolkit``.
    """
    modo, roles = leer_roles(tokens)

    def color(rol: str) -> str:
        return f"{{color.{modo}.{rol}}}"

    colores = {ranura: color(rol) for ranura, rol in COLORES_RIEL.items()}
    # En oscuro el riel se separa por luz y no lleva línea.
    if modo == "claro":
        colores["rielBorde"] = color("borde")
    boton = {
        "fontSize": 14,
        "fontWeight": 600,
        "iconoSize": 18,
        "gapIconoTexto": 8,
        "paddingX": 18,
        "h": 44,
        "radio": 22,
    }
    geometria = {
        "margenContenido": "{dimension.margen}",
        "canaleta": "{dimension.canaleta}",
        "bandaPie": "{dimension.bandaPie}",
        "cabecera": {"h": ALTO_CABECERA_PX},
        "rielAncho": {"w": ANCHO_RIEL_PX},
        "titular": {
            "y": 24,
            "h": 72,
            "lead": {"fontSize": "{tipo.tamano.titular}", "fontWeight": 600, "lineHeight": 1.2},
        },
        "pie": {"y": 1064, "fontSize": "{tipo.tamano.pie}", "fontWeight": 400},
        "botonAyuda": {
            "texto": "¿Cómo leer?",
            **boton,
            "colorFondo": color("accion"),
            "colorTexto": color("sobreAccion"),
            "icono": armar_icono(ICONO_AYUDA, roles["sobreAccion"]),
            "margenDerechoCabecera": "{dimension.margen}",
        },
        "botonRestablecer": {
            "texto": "Restablecer filtros",
            **boton,
            "estilo": "contorno",
            "colorFondo": color("panel"),
            "colorTexto": color("tinta"),
            "colorBorde": color("borde"),
            "icono": armar_icono(ICONO_RESTABLECER, roles["tinta"]),
            "margenDerechoFiltros": "{dimension.margen}",
            "margenMinimoContraFiltros": 0,
        },
    }
    if nivel == "operativo":
        geometria["corte"] = {"w": 216, "h": 48, "margenDerecho": 24, "gapAntes": 16}
    riel = tokens["$extensions"]["galeria"].get("riel")
    if riel in COLORES_POR_RIEL:
        colores |= {ranura: color(rol) for ranura, rol in COLORES_POR_RIEL[riel].items()}
    if riel in (RIEL_COMPACTO, RIEL_ICONOS):
        aplicar_riel_compacto(geometria, color, roles)
    if riel == RIEL_ICONOS:
        aplicar_iconos_y_cabecera(geometria)
    if riel == RIEL_ANCHO_ICONOS:
        aplicar_cabecera_ancha(geometria)
    return {
        "$comment": AVISO_GENERADO,
        "plantilla": PLANTILLAS_CHROME[nivel],
        "lienzo": {"w": 1920, "h": 1080},
        "tokens": ruta_tokens,
        "fuente": "{tipo.familia}",
        "familiaSemibold": "{tipo.familiaSemibold}",
        "fuenteRespaldoCss": "system-ui, sans-serif",
        "textos": {"pie": "Página {n} de {m}", "sufijoFiltro": ""},
        "colores": colores,
        "geometria": geometria,
    }


def aplicar_riel_compacto(
    geometria: dict, color: Callable[[str], str], roles: dict[str, str]
) -> None:
    """Pasa el chrome al riel compacto: filtros en fila y botones sin relleno.

    Args:
        geometria: la del tema con riel ancho; se modifica.
        color: arma la referencia de un rol.
        roles: hex de cada rol, para los íconos.
    """
    del geometria["rielAncho"]
    radio = "{dimension.radio}"
    geometria["rielCompacto"] = {
        "w": ANCHO_RIEL_COMPACTO_PX,
        "marca": {"rx": radio},
        "pagina": {"numero": {"rx": radio}},
        "filtros": {"y": Y_FILTROS_COMPACTO_PX},
    }
    geometria["titular"] |= {"y": 24, "h": 40}
    geometria["botonRestablecer"].pop("estilo")
    geometria["botonRestablecer"].pop("colorBorde")
    for nombre, trazo in (("botonAyuda", ICONO_AYUDA), ("botonRestablecer", ICONO_RESTABLECER)):
        geometria[nombre] |= {
            "paddingX": 0,
            "radio": radio,
            "colorFondo": color("lienzo"),
            "colorTexto": color("tinta"),
            "icono": armar_icono(trazo, roles["tinta"]),
        }


def aplicar_iconos_y_cabecera(geometria: dict) -> None:
    """Suma al riel compacto un ícono por página y la cabecera con sus dos nombres.

    La cabecera lleva el nombre de la página, el del reporte debajo, un filete y el titular.

    Args:
        geometria: la del tema con riel compacto; se modifica.
    """
    geometria["rielCompacto"] |= {
        "pagina": {
            "y": 128,
            "fontWeightActiva": 700,
            "icono": {
                "lado": 26,
                "y": 9,
                "base": 52,
                "paso": 78,
                "bloque": {"x": 8, "w": 72, "h": 62, "rx": "{dimension.radio}"},
                "acento": {"w": 4},
            },
        },
        "cabecera": CABECERA_CON_FILETE,
        "filtros": {"y": 80, "margenInferior": 16},
    }
    geometria["titular"]["y"] = 21
    if "corte" in geometria:
        geometria["corte"]["w"] = ANCHO_CONTEXTO_PX


def aplicar_cabecera_ancha(geometria: dict) -> None:
    """Suma al riel ancho la cabecera con sus dos nombres, el filete y el titular.

    El contexto del período va bajo el titular, a la altura del nombre del reporte: los filtros
    están en el riel y no hay una fila donde ponerlo. El área de contenido no se mueve.

    Args:
        geometria: la del tema con riel ancho; se modifica.
    """
    geometria["rielAncho"]["cabecera"] = CABECERA_CON_FILETE
    geometria["cabecera"]["h"] = ALTO_CABECERA_CON_FILETE_PX
    geometria["titular"] |= {
        "y": 18,
        "h": 78,
        "lead": {"fontSize": 22, "fontWeight": 600, "lineHeight": 1.45},
    }


def armar_config_vega(tokens: dict) -> dict:
    """Arma la ``config`` de Vega y Vega-Lite de un reporte.

    Args:
        tokens: tokens compuestos.

    Returns:
        La configuración; ``style.foco`` es el estado de lo elegido y ``style.contexto``, lo que
        acompaña.
    """
    _, roles = leer_roles(tokens)
    familia = tokens["tipo"]["familia"]["$value"][0]
    semibold = tokens["tipo"]["familiaSemibold"]["$value"][0]
    etiqueta = leer_pixeles(tokens, "tipo", "tamano", "etiqueta")
    ejes = {
        "labelColor": roles["tintaSuave"],
        "labelFontSize": etiqueta,
        "titleColor": roles["tintaSuave"],
        "domainColor": roles["borde"],
        "tickColor": roles["borde"],
        "gridColor": roles["borde"],
    }
    series = tokens["$extensions"]["galeria"]["series"]
    return {
        "$comment": AVISO_GENERADO,
        "background": "transparent",
        "font": familia,
        "view": {"stroke": None},
        "axis": ejes,
        "legend": {"labelColor": roles["tintaSuave"], "titleColor": roles["tintaSuave"]},
        "title": {
            "color": roles["tinta"],
            "font": semibold,
            "fontSize": leer_pixeles(tokens, "tipo", "tamano", "cuerpo"),
        },
        "mark": {"color": roles["principal"]},
        "text": {"color": roles["tinta"], "fontSize": etiqueta},
        "range": {"category": [roles[rol] for rol in series]},
        "style": {
            "contexto": {"color": roles["contexto"]},
            "foco": {"stroke": roles["foco"], "strokeWidth": 2},
        },
    }


def nombrar_medida_color(rol: str) -> str:
    """Nombra la medida de color de un rol: ``tintaSuave`` sale como ``CO Tinta Suave``.

    Args:
        rol: rol de color en ``camelCase``.

    Returns:
        El nombre de la medida.
    """
    palabras = PATRON_MAYUSCULA.split(rol)
    return "CO " + " ".join(palabra[0].upper() + palabra[1:] for palabra in palabras)


def armar_medidas_color(tokens: dict, reporte: str) -> str:
    """Arma el bloque TMDL de una medida ``CO *`` por rol de color.

    Args:
        tokens: tokens compuestos.
        reporte: nombre del reporte, que fija cada ``lineageTag``.

    Returns:
        El bloque, con su sangría de tabla y una línea en blanco al final.
    """
    modo, roles = leer_roles(tokens)
    valores = list(roles.values())
    lineas = []
    for rol, valor in roles.items():
        reglas = list(REGLAS_BPA_CO)
        if valores.count(valor) > 1:
            reglas.append(REGLA_BPA_DUPLICADA)
        etiqueta = uuid.uuid5(uuid.NAMESPACE_URL, f"vitrina/{reporte}/CO/{rol}")
        anotacion = json.dumps({"RuleIDs": reglas}, separators=(",", ":"))
        lineas += [
            f"\t/// Propósito : color del rol {rol}, modo {modo}; {MARCA_CO}",
            f"\tmeasure '{nombrar_medida_color(rol)}' = \"{valor}\"",
            "\t\tisHidden",
            "\t\tdisplayFolder: Diseño",
            f"\t\tlineageTag: {etiqueta}",
            "",
            f"\t\tannotation BestPracticeAnalyzer_IgnoreRules = {anotacion}",
            "",
        ]
    return "\n".join(lineas) + "\n"


def reemplazar_medidas_color(tmdl: str, bloque: str) -> str:
    """Cambia en un ``Medidas.tmdl`` las medidas ``CO *`` generadas; las demás no se tocan.

    Args:
        tmdl: texto de la tabla, con saltos LF.
        bloque: el bloque nuevo, de ``armar_medidas_color``.

    Returns:
        La tabla con el bloque donde estaba el anterior o, la primera vez, antes de su columna.

    Raises:
        ValueError: si la tabla no tiene la columna que marca el final de las medidas.
    """
    resto: list[str] = []
    lugar: int | None = None
    saltando = descripcion_pendiente = False
    for linea in tmdl.split("\n"):
        if linea.startswith("\t///") and linea.endswith(MARCA_CO):
            saltando = descripcion_pendiente = True
            lugar = len(resto) if lugar is None else lugar
            continue
        if saltando and PATRON_OBJETO.match(linea):
            # La primera medida tras la descripción es la del propio bloque.
            if descripcion_pendiente and linea.startswith("\tmeasure 'CO "):
                descripcion_pendiente = False
                continue
            saltando = False
        if not saltando:
            resto.append(linea)
    marca = "\tcolumn Columna1"
    if marca not in resto:
        raise ValueError("Medidas.tmdl inválido: falta la columna Columna1")
    lugar = resto.index(marca) if lugar is None else lugar
    return "\n".join(resto[:lugar] + bloque.removesuffix("\n").split("\n") + resto[lugar:])


def convertir_a_literal(valor: bool | float | str | dict) -> dict:
    """Convierte un valor del tema a la forma en que el PBIR guarda una propiedad.

    Args:
        valor: lógico, número, texto o color sólido.

    Returns:
        La expresión literal; un color conserva su envoltura ``solid``.
    """
    if isinstance(valor, dict):
        color = convertir_a_literal(valor["solid"]["color"])
        return {"solid": {"color": color}}
    # bool es subclase de int: se mira primero.
    if isinstance(valor, bool):
        texto = str(valor).lower()
    elif isinstance(valor, int | float):
        texto = f"{valor:g}D"
    else:
        texto = f"'{valor}'"
    return {"expr": {"Literal": {"Value": texto}}}


def armar_contenedor(tokens: dict) -> dict:
    """Arma el contenedor explícito de un visual: el servicio no dibuja el del comodín del tema.

    Args:
        tokens: tokens compuestos, con un solo modo.

    Returns:
        ``background``, ``border`` y ``dropShadow`` como los guarda ``visualContainerObjects``.
    """
    modo, _ = leer_roles(tokens)
    return {
        nombre: [
            {"properties": {clave: convertir_a_literal(valor) for clave, valor in valores.items()}}
        ]
        for nombre, valores in armar_superficie(tokens, modo).items()
    }


def es_superficie(visual: dict) -> bool:
    """Dice si un visual dibuja su contenedor; los que van sobre otra pieza apagan su fondo.

    Args:
        visual: contenido de un ``visual.json``.

    Returns:
        Falso para un grupo y para un visual con ``background.show`` en ``false``.
    """
    if "visual" not in visual:
        return False
    fondos = visual["visual"].get("visualContainerObjects", {}).get("background", [])
    apagado = convertir_a_literal(valor=False)
    return not any(fondo["properties"].get("show") == apagado for fondo in fondos)


def aplicar_contenedor(texto: str, contenedor: dict) -> str:
    """Escribe el contenedor en un ``visual.json`` que es una superficie.

    Args:
        texto: contenido del archivo, con saltos LF.
        contenedor: el de ``armar_contenedor``.

    Returns:
        El archivo con su contenedor; el mismo texto si no es una superficie o si ya lo lleva.
    """
    visual = json.loads(texto)
    if not es_superficie(visual):
        return texto
    actual = visual["visual"].setdefault("visualContainerObjects", {})
    # El texto vuelve intacto si el contenido ya coincide: Desktop guarda con otro formato.
    if all(actual.get(nombre) == valor for nombre, valor in contenedor.items()):
        return texto
    actual.update(contenedor)
    return json.dumps(visual, ensure_ascii=False, indent=2)


def derivados_reporte(carpeta: Path) -> dict[str, str]:
    """Arma los derivados de un reporte rediseñado.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        El texto de cada derivado por su ruta relativa al reporte; vacío si el reporte todavía
        usa la superficie vigente.
    """
    tokens = leer_json(carpeta / "diseno" / "tokens.json")
    if "superficie" not in tokens.get("$extensions", {}).get("galeria", {}):
        return {}
    nivel = leer_json(carpeta / "diseno" / "estilo.json")["nivel"]
    ruta_tokens = f"reportes/{carpeta.name}/diseno/tokens.json"
    derivados = {
        "diseno/chrome/tema.json": serializar(armar_tema_chrome(tokens, nivel, ruta_tokens)),
        "diseno/vega-config.json": serializar(armar_config_vega(tokens)),
    }
    bloque = armar_medidas_color(tokens, carpeta.name)
    for ruta in sorted(carpeta.glob("pbip/*.SemanticModel/definition/tables/Medidas.tmdl")):
        tmdl = ruta.read_text(encoding="utf-8")
        derivados[ruta.relative_to(carpeta).as_posix()] = reemplazar_medidas_color(tmdl, bloque)
    contenedor = armar_contenedor(tokens)
    for ruta in sorted(carpeta.glob(PATRON_VISUALES)):
        texto = ruta.read_text(encoding="utf-8")
        derivados[ruta.relative_to(carpeta).as_posix()] = aplicar_contenedor(texto, contenedor)
    return derivados


def armar_variables_marcas(raiz: Path) -> str:
    """Arma las variables CSS de cada marca del catálogo de componentes.

    Args:
        raiz: raíz del repo.

    Returns:
        El contenido de ``marcas.css``.
    """
    bloques = [f"/* {AVISO_GENERADO} */"]
    for marca, (nivel, direccion) in MARCAS_CATALOGO.items():
        tokens = componer_estilo(raiz, {"nivel": nivel, "marca": marca, "direccion": direccion})
        _, roles = leer_roles(tokens)
        radio = leer_pixeles(tokens, "dimension", "radio")
        sombra = "none"
        if "elevacion" in tokens:
            partes = [
                f"{leer_pixeles(tokens, 'elevacion', clave)}px"
                for clave in ("desplazamientoX", "desplazamientoY", "desenfoque", "extension")
            ]
            sombra = " ".join([*partes, tokens["elevacion"]["color"]["$value"]])
        variables = [f"  --{rol}: {valor};" for rol, valor in roles.items()]
        variables += [f"  --radio: {radio}px;", f"  --sombra: {sombra};"]
        bloques.append(f'[data-marca="{marca}"] {{\n' + "\n".join(variables) + "\n}")
    return "\n\n".join(bloques) + "\n"


def escribir(ruta: Path, texto: str) -> None:
    """Escribe un derivado y conserva los saltos de línea que el archivo ya tenía.

    Args:
        ruta: el derivado.
        texto: su contenido, con saltos LF.
    """
    # Desktop guarda el TMDL en CRLF: reescribirlo en LF marcaría todo el archivo como cambiado.
    salto = "\r\n" if ruta.is_file() and b"\r\n" in ruta.read_bytes() else "\n"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8", newline=salto)


def main(argumentos: list[str] | None = None) -> int:
    """Genera los derivados de cada reporte rediseñado y las variables del catálogo.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 al terminar.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    total = 0
    for ruta_tokens in sorted(RAIZ.glob("reportes/*/diseno/tokens.json")):
        carpeta = ruta_tokens.parents[1]
        derivados = derivados_reporte(carpeta)
        for relativa, texto in derivados.items():
            escribir(carpeta / relativa, texto)
        total += len(derivados)
    escribir(RAIZ / RUTA_CATALOGO, armar_variables_marcas(RAIZ))
    logger.info("Generados %d derivados de reporte y las variables del catálogo", total)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
