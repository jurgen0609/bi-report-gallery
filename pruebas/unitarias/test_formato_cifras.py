"""Pruebas de la convención de formato de las cifras de Finanzas (wireframe del reporte).

Entradas  : las medidas y los visuales Deneb del PBIP de ``finanzas-banca``.
Salidas   : una prueba por regla: locale de las medidas, separadores, abreviaturas
            y unidad de los tooltips.
"""

import json
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_PBIP = RAIZ / "reportes" / "finanzas-banca" / "pbip"
CARPETA_PAGINAS = CARPETA_PBIP / "finanzas-banca.Report" / "definition" / "pages"
RUTA_MEDIDAS = (
    CARPETA_PBIP / "finanzas-banca.SemanticModel" / "definition" / "tables" / "Medidas.tmdl"
)
VISUALES_DENEB = sorted(
    ruta
    for ruta in CARPETA_PAGINAS.glob("*/visuals/*/visual.json")
    if '"jsonSpec"' in ruta.read_text(encoding="utf-8")
)
# Todo format() de un tooltip declara su unidad: monto, porcentaje o puntos.
PATRON_FORMATO_SIN_UNIDAD = re.compile(r"format\([^()]*\)(?!\s*\+\s*' (?:M|K|%|pp)')")


def leer_spec(ruta: Path) -> dict:
    visual = json.loads(ruta.read_text(encoding="utf-8"))
    propiedades = visual["visual"]["objects"]["vega"][0]["properties"]
    literal = propiedades["jsonSpec"]["expr"]["Literal"]["Value"]
    return json.loads(literal[1:-1].replace("''", "'"))


def buscar_valores(nodo: object, clave: str) -> list:
    """Devuelve todos los valores de una clave en cualquier nivel del spec."""
    if isinstance(nodo, dict):
        propios = [nodo[clave]] if clave in nodo else []
        return propios + [v for hijo in nodo.values() for v in buscar_valores(hijo, clave)]
    if isinstance(nodo, list):
        return [v for hijo in nodo for v in buscar_valores(hijo, clave)]
    return []


def test_las_medidas_escriben_con_la_locale_de_la_convencion() -> None:
    texto = RUTA_MEDIDAS.read_text(encoding="utf-8")

    assert "measure 'PA Locale' = \"es-PE\"" in texto
    assert '"es-ES"' not in texto


def test_los_millones_se_abrevian_con_m() -> None:
    textos = [RUTA_MEDIDAS.read_text(encoding="utf-8")]
    textos += [ruta.read_text(encoding="utf-8") for ruta in VISUALES_DENEB]

    # «millones» solo se escribe donde no acompaña a una cifra, como en «millones de soles».
    assert [x for texto in textos for x in re.findall(r'mill\.|&\s*" millones', texto)] == []


def test_hay_cinco_graficos_deneb() -> None:
    assert len(VISUALES_DENEB) == 5


@pytest.mark.parametrize("ruta", VISUALES_DENEB, ids=lambda ruta: ruta.parent.name)
def test_cada_grafico_usa_coma_de_miles_y_punto_decimal(ruta: Path) -> None:
    locales = buscar_valores(leer_spec(ruta), "locale")

    assert [(x["number"]["decimal"], x["number"]["thousands"]) for x in locales] == [(".", ",")]


@pytest.mark.parametrize("ruta", VISUALES_DENEB, ids=lambda ruta: ruta.parent.name)
def test_cada_cifra_de_tooltip_declara_su_unidad(ruta: Path) -> None:
    tooltips = [t["signal"] for t in buscar_valores(leer_spec(ruta), "tooltip")]

    assert tooltips
    assert [t for t in tooltips if PATRON_FORMATO_SIN_UNIDAD.search(t)] == []
