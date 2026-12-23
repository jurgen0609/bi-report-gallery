"""Pruebas de la convención de formato de las cifras de cada reporte (wireframe del reporte).

Entradas  : las medidas y los visuales Deneb del PBIP de ``finanzas-banca``, de
            ``operaciones-mineria``, de ``comercial-banca`` y de ``desercion-educacion``.
Salidas   : una prueba por regla y por reporte: locale de las medidas, separadores,
            abreviaturas y unidad de los tooltips.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Reporte:
    """Lo que cambia de un reporte a otro: su carpeta, los gráficos Deneb y las unidades."""

    nombre: str
    graficos_deneb: int
    # Todo format() de un tooltip declara su unidad: la alternancia de unidades del reporte.
    unidades: str
    # Gráficos sin tooltip a propósito: su visual queda debajo de otro y no recibe el puntero, el
    # prototipo firmado no lo dibuja o es un control sin cifras.
    sin_tooltip: frozenset[str] = frozenset()
    # Cultura con que las medidas formatean los textos.
    locale: str = "es-PE"

    @property
    def carpeta_pbip(self) -> Path:
        return RAIZ / "reportes" / self.nombre / "pbip"

    @property
    def ruta_medidas(self) -> Path:
        modelo = self.carpeta_pbip / f"{self.nombre}.SemanticModel"
        return modelo / "definition" / "tables" / "Medidas.tmdl"

    @property
    def visuales_deneb(self) -> list[Path]:
        paginas = self.carpeta_pbip / f"{self.nombre}.Report" / "definition" / "pages"
        return sorted(
            ruta
            for ruta in paginas.glob("*/visuals/*/visual.json")
            if '"jsonSpec"' in ruta.read_text(encoding="utf-8")
        )

    @property
    def patron_formato_sin_unidad(self) -> re.Pattern[str]:
        # El argumento admite un nivel de paréntesis: ``format(round(x * 100) / 100, ',.1f')``.
        return re.compile(rf"format\((?:[^()]|\([^()]*\))*\)(?!\s*\+\s*' (?:{self.unidades})')")


REPORTES = [
    Reporte(
        "finanzas-banca",
        graficos_deneb=5,
        unidades="M|K|%|pp",
        sin_tooltip=frozenset(
            {"p1_grf_puente", "p1_grf_cierre", "p2_grf_meses", "p2_grf_mora", "p2_grf_desembolsos"}
        ),
    ),
    Reporte("operaciones-mineria", graficos_deneb=1, unidades="t"),
    Reporte(
        "comercial-banca",
        graficos_deneb=7,
        unidades="M|K|%|pp|solicitudes",
        sin_tooltip=frozenset({"p1_grf_ranking", "p2_grf_colocaciones", "p2_grf_selector"}),
    ),
    # Los porcentajes de la calibración son los únicos con format() en un tooltip; la curva y las
    # franjas de la página 2 no llevan tooltip, igual que el prototipo.
    Reporte(
        "desercion-educacion",
        graficos_deneb=6,
        unidades="%",
        sin_tooltip=frozenset({"p2_grf_curva", "p2_grf_franjas"}),
        locale="en-US",
    ),
]
CASOS_DENEB = [
    pytest.param(reporte, ruta, id=f"{reporte.nombre}-{ruta.parent.name}")
    for reporte in REPORTES
    for ruta in reporte.visuales_deneb
]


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


@pytest.mark.parametrize("reporte", REPORTES, ids=lambda reporte: reporte.nombre)
def test_las_medidas_escriben_con_la_locale_de_la_convencion(reporte: Reporte) -> None:
    texto = reporte.ruta_medidas.read_text(encoding="utf-8")

    assert f"measure 'PA Locale' = \"{reporte.locale}\"" in texto
    assert '"es-ES"' not in texto


@pytest.mark.parametrize("reporte", REPORTES, ids=lambda reporte: reporte.nombre)
def test_los_millones_se_abrevian_con_m(reporte: Reporte) -> None:
    textos = [reporte.ruta_medidas.read_text(encoding="utf-8")]
    textos += [ruta.read_text(encoding="utf-8") for ruta in reporte.visuales_deneb]

    # «millones» solo se escribe donde no acompaña a una cifra, como en «millones de soles».
    assert [x for texto in textos for x in re.findall(r'mill\.|&\s*" millones', texto)] == []


@pytest.mark.parametrize("reporte", REPORTES, ids=lambda reporte: reporte.nombre)
def test_cada_reporte_tiene_los_graficos_deneb_que_declara(reporte: Reporte) -> None:
    assert len(reporte.visuales_deneb) == reporte.graficos_deneb


@pytest.mark.parametrize(("reporte", "ruta"), CASOS_DENEB)
def test_cada_grafico_usa_coma_de_miles_y_punto_decimal(reporte: Reporte, ruta: Path) -> None:
    locales = buscar_valores(leer_spec(ruta), "locale")

    assert [(x["number"]["decimal"], x["number"]["thousands"]) for x in locales] == [(".", ",")]


@pytest.mark.parametrize(("reporte", "ruta"), CASOS_DENEB)
def test_cada_cifra_de_tooltip_declara_su_unidad(reporte: Reporte, ruta: Path) -> None:
    tooltips = [t["signal"] for t in buscar_valores(leer_spec(ruta), "tooltip")]

    assert bool(tooltips) == (ruta.parent.name not in reporte.sin_tooltip)
    assert [t for t in tooltips if reporte.patron_formato_sin_unidad.search(t)] == []
