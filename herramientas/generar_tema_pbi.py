"""Genera el tema de Power BI de un reporte desde los tokens de su design system.

Entradas  : ``reportes/<reporte>/diseno/tokens.json`` (DTCG), con el nombre del tema y los roles de
            serie en ``$extensions.galeria``.
Salidas   : ``reportes/<reporte>/diseno/tema-<modo>.json``, uno por modo de color, con ``$schema``.
Ejecución : ``.venv/Scripts/python -m herramientas.generar_tema_pbi --reporte <reporte>``.
"""

import argparse
import json
import logging
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# Esquema de temas de la versión de Power BI Desktop con la que se construyen los reportes.
ESQUEMA_TEMA = (
    "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/"
    "Report%20Theme%20JSON%20Schema/reportThemeSchema-2.160.json"
)
# Power BI expresa los tamaños de letra del tema en puntos: 1 px son 0,75 pt a 96 ppp.
PUNTOS_POR_PIXEL = 0.75
# El esquema de temas admite hasta 60 pt en textClasses.callout: una cifra mayor, como la del nivel
# operativo, se fija en el visual.
MAXIMO_PUNTOS_CALLOUT = 60
TRANSPARENCIA_TOTAL = 100
# El tema solo recibe #RRGGBB.
LARGO_HEX_CON_ALFA = 9
ALFA_TRANSPARENTE = "00"
ALFA_OPACO = "FF"
ALFA_MAXIMO = 255
# Visuales que van sobre el riel o la cabecera: no son una superficie y no llevan sombra.
VISUALES_SIN_SOMBRA = ("slicer", "actionButton")
SUPERFICIE_PLANA = "plana"

logger = logging.getLogger(__name__)


def leer_tokens(ruta_tokens: Path) -> dict:
    """Lee el archivo de tokens.

    Args:
        ruta_tokens: archivo DTCG del design system.

    Returns:
        El contenido del archivo.
    """
    return json.loads(ruta_tokens.read_text(encoding="utf-8"))


def leer_pixeles(tokens: dict, *ruta: str) -> float:
    """Lee una dimensión en px por su ruta dentro de los tokens.

    Args:
        tokens: contenido del archivo de tokens.
        *ruta: claves desde la raíz hasta el token, como ``"tipo", "tamano", "cuerpo"``.

    Returns:
        El valor en px.

    Raises:
        ValueError: si la dimensión no está en px.
    """
    nodo = tokens
    for clave in ruta:
        nodo = nodo[clave]
    valor = nodo["$value"]
    if valor.get("unit") != "px":
        raise ValueError(f"Dimensión inválida en {'.'.join(ruta)}: {valor}")
    return valor["value"]


def convertir_a_puntos(pixeles: float) -> float:
    """Convierte un tamaño de letra de px a pt, con medio punto de precisión.

    Args:
        pixeles: tamaño en px.

    Returns:
        El tamaño en pt redondeado a 0,5.
    """
    return round(pixeles * PUNTOS_POR_PIXEL * 2) / 2


def armar_color_solido(color_hex: str) -> dict:
    """Arma el objeto de color sólido que usan los estilos de visual.

    Args:
        color_hex: color como ``#RRGGBB``.

    Returns:
        El objeto ``{"solid": {"color": ...}}``.
    """
    return {"solid": {"color": color_hex}}


def resolver_color_borde(colores: dict) -> str:
    """Resuelve el color del borde de los visuales en el formato que acepta el tema.

    Args:
        colores: colores del modo, por rol.

    Returns:
        ``bordePanel`` como ``#RRGGBB``; si es transparente, el color de ``panel``, que lo hace
        invisible y conserva el radio.

    Raises:
        ValueError: si ``bordePanel`` es semitransparente, que el tema no puede expresar.
    """
    borde = colores["bordePanel"]
    if len(borde) != LARGO_HEX_CON_ALFA:
        return borde
    alfa = borde[-2:].upper()
    if alfa == ALFA_TRANSPARENTE:
        return colores["panel"]
    if alfa == ALFA_OPACO:
        return borde[:-2]
    raise ValueError(f"Color de borde inválido para el tema: {borde}")


def armar_sombra(tokens: dict) -> dict:
    """Arma la sombra de los visuales desde la elevación de la superficie.

    Args:
        tokens: contenido del archivo de tokens.

    Returns:
        La propiedad ``dropShadow`` del tema; apagada si la superficie no tiene elevación.
    """
    elevacion = tokens.get("elevacion")
    if elevacion is None:
        return {"show": False}
    color = elevacion["color"]["$value"]
    alfa = int(color[7:9], 16) / ALFA_MAXIMO
    derecha = leer_pixeles(tokens, "elevacion", "desplazamientoX")
    abajo = leer_pixeles(tokens, "elevacion", "desplazamientoY")
    return {
        "show": True,
        "position": "Outer",
        "preset": "Custom",
        "color": armar_color_solido(color[:7]),
        "transparency": round((1 - alfa) * TRANSPARENCIA_TOTAL),
        "angle": round(math.degrees(math.atan2(abajo, derecha))) % 360,
        "shadowDistance": round(math.hypot(derecha, abajo)),
        "shadowBlur": leer_pixeles(tokens, "elevacion", "desenfoque"),
        "shadowSpread": leer_pixeles(tokens, "elevacion", "extension"),
    }


def armar_superficie(tokens: dict, modo: str) -> dict:
    """Arma la superficie de un visual: fondo, borde con su radio y sombra.

    La usan el comodín del tema y el contenedor explícito de cada visual.

    Args:
        tokens: contenido del archivo de tokens.
        modo: ``claro`` u ``oscuro``.

    Returns:
        Las propiedades ``background``, ``border`` y ``dropShadow``.

    Raises:
        KeyError: si el modo o un rol de color no existe en los tokens.
    """
    colores = {
        rol: nodo["$value"]
        for rol, nodo in tokens["color"][modo].items()
        if not rol.startswith("$")
    }
    # Las superficies flotante y por luz no dibujan borde: lleva el color del panel, con su radio.
    es_rediseno = "superficie" in tokens["$extensions"]["galeria"]
    color_borde = colores["panel"] if es_rediseno else resolver_color_borde(colores)
    # En la superficie plana los visuales van directo sobre el lienzo, sin caja.
    lleva_caja = tokens["$extensions"]["galeria"].get("superficie") != SUPERFICIE_PLANA
    return {
        "background": {
            "show": lleva_caja,
            "color": armar_color_solido(colores["panel"]),
            "transparency": 0,
        },
        "border": {
            "show": lleva_caja,
            "color": armar_color_solido(color_borde),
            "radius": leer_pixeles(tokens, "dimension", "radio"),
        },
        "dropShadow": armar_sombra(tokens),
    }


def armar_tema(tokens: dict, modo: str) -> dict:
    """Arma el tema de Power BI de un modo.

    Args:
        tokens: contenido del archivo de tokens.
        modo: ``claro`` u ``oscuro``.

    Returns:
        El tema como diccionario, listo para serializar.

    Raises:
        KeyError: si el modo o un rol de color no existe en los tokens.
    """
    colores = {
        rol: nodo["$value"]
        for rol, nodo in tokens["color"][modo].items()
        if not rol.startswith("$")
    }
    extension = tokens["$extensions"]["galeria"]
    familia = tokens["tipo"]["familia"]["$value"][0]
    familia_semibold = tokens["tipo"]["familiaSemibold"]["$value"][0]
    tamano_etiqueta = convertir_a_puntos(leer_pixeles(tokens, "tipo", "tamano", "etiqueta"))
    tamano_cuerpo = convertir_a_puntos(leer_pixeles(tokens, "tipo", "tamano", "cuerpo"))
    tamano_kpi = min(
        convertir_a_puntos(leer_pixeles(tokens, "tipo", "tamano", "kpi")), MAXIMO_PUNTOS_CALLOUT
    )
    superficie = armar_superficie(tokens, modo)
    estilos_sin_sombra = (
        {visual: {"*": {"dropShadow": [{"show": False}]}} for visual in VISUALES_SIN_SOMBRA}
        if superficie["dropShadow"]["show"]
        else {}
    )
    return {
        "$schema": ESQUEMA_TEMA,
        "name": f"{extension['nombreTema']} ({modo})",
        "dataColors": [colores[rol] for rol in extension["series"]],
        "foreground": colores["tinta"],
        "foregroundNeutralSecondary": colores["tintaSuave"],
        "background": colores["panel"],
        "backgroundLight": colores["lienzo"],
        "backgroundNeutral": colores["borde"],
        "tableAccent": colores["principal"],
        "good": colores["bien"],
        "neutral": colores["aviso"],
        "bad": colores["falla"],
        "maximum": colores["principal"],
        "center": colores["serieSecundaria"],
        "minimum": colores["panel"],
        "hyperlink": colores["principal"],
        "visitedHyperlink": colores["principal"],
        "textClasses": {
            "callout": {"fontSize": tamano_kpi, "fontFace": familia, "color": colores["tinta"]},
            "title": {
                "fontSize": tamano_cuerpo,
                "fontFace": familia_semibold,
                "color": colores["tinta"],
            },
            "header": {
                "fontSize": tamano_cuerpo,
                "fontFace": familia_semibold,
                "color": colores["tinta"],
            },
            "label": {
                "fontSize": tamano_etiqueta,
                "fontFace": familia,
                "color": colores["tintaSuave"],
            },
        },
        "visualStyles": {
            "*": {
                "*": {
                    **{nombre: [valores] for nombre, valores in superficie.items()},
                    "title": [
                        {
                            "fontFamily": familia_semibold,
                            "fontSize": tamano_cuerpo,
                            "fontColor": armar_color_solido(colores["tinta"]),
                        }
                    ],
                }
            },
            "page": {
                "*": {
                    "background": [{"transparency": TRANSPARENCIA_TOTAL}],
                    "outspace": [{"color": armar_color_solido(colores["lienzo"])}],
                }
            },
            **estilos_sin_sombra,
        },
    }


def armar_temas(ruta_tokens: Path) -> dict[str, str]:
    """Arma el texto de los temas de un design system.

    Args:
        ruta_tokens: archivo DTCG.

    Returns:
        El JSON de cada tema, por nombre de archivo.
    """
    tokens = leer_tokens(ruta_tokens)
    temas = {}
    for modo in (m for m in tokens["color"] if not m.startswith("$")):
        texto = json.dumps(armar_tema(tokens, modo), ensure_ascii=False, indent=2)
        temas[f"tema-{modo}.json"] = texto + "\n"
    return temas


def main(argumentos: list[str] | None = None) -> int:
    """Genera los temas de un reporte.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 al terminar.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpeta = RAIZ / "reportes" / opciones.reporte / "diseno"
    temas = armar_temas(carpeta / "tokens.json")
    for nombre, texto in temas.items():
        # newline vacío no traduce los saltos: el tema queda en LF también en Windows.
        (carpeta / nombre).write_text(texto, encoding="utf-8", newline="")
    logger.info("Generados %d temas de %s", len(temas), opciones.reporte)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
