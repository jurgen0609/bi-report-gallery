"""Prueba el diccionario de cada sector contra su gold y, en banca, contra las medidas.

Entradas  : ``docs/diccionario/<sector>.md``, ``gold/<sector>/*.parquet`` y el ``Medidas.tmdl``
            de Finanzas.
Salidas   : falla si el diccionario omite una columna o nombra una columna o medida que no existe.
"""

import re
from pathlib import Path

import pytest

from herramientas.introspectar_gold import introspectar

RAIZ = Path(__file__).resolve().parents[2]
SECTORES = ("banca", "mineria")
RUTA_DICCIONARIO = RAIZ / "docs/diccionario/banca.md"
RUTA_MEDIDAS = (
    RAIZ
    / "reportes/finanzas-banca/pbip/finanzas-banca.SemanticModel/definition/tables/Medidas.tmdl"
)
SECCION_KPI = "## KPI y medidas"
PATRON_TABLA = re.compile(r"^## `(?P<tabla>(?:dim|hecho)_\w+)`$")
PATRON_COLUMNA = re.compile(r"^\| `(?P<columna>\w+)` \|")
PATRON_NOMBRE = re.compile(r"`([^`]+)`")
PATRON_MEDIDA = re.compile(
    r"^\s*measure (?:'(?P<citada>[^']+)'|(?P<simple>[^\s=]+))", re.MULTILINE
)


def leer_tablas(texto: str) -> dict[str, list[str]]:
    tablas: dict[str, list[str]] = {}
    actual = None
    for linea in texto.splitlines():
        if linea.startswith("## "):
            encabezado = PATRON_TABLA.match(linea)
            actual = encabezado["tabla"] if encabezado else None
            if actual:
                tablas[actual] = []
        elif actual and (fila := PATRON_COLUMNA.match(linea)):
            tablas[actual].append(fila["columna"])
    return tablas


def comparar(diccionario: dict[str, list[str]], gold: dict[str, list[str]]) -> list[str]:
    problemas = []
    for tabla in sorted(diccionario.keys() | gold.keys()):
        escritas = set(diccionario.get(tabla, []))
        reales = set(gold.get(tabla, []))
        problemas += [f"Falta en el diccionario: {tabla}.{c}" for c in sorted(reales - escritas)]
        problemas += [f"No existe en el gold: {tabla}.{c}" for c in sorted(escritas - reales)]
    return problemas


def leer_gold(sector: str) -> dict[str, list[str]]:
    tablas = introspectar(RAIZ / "gold" / sector)["tablas"]
    return {
        tabla: [columna["nombre"] for columna in columnas] for tabla, columnas in tablas.items()
    }


@pytest.mark.parametrize("sector", SECTORES)
def test_el_diccionario_nombra_exactamente_las_columnas_del_gold(sector):
    ruta = RAIZ / "docs/diccionario" / f"{sector}.md"
    diccionario = leer_tablas(ruta.read_text(encoding="utf-8"))
    assert comparar(diccionario, leer_gold(sector)) == []


def test_una_fila_borrada_del_diccionario_se_reporta():
    texto = RUTA_DICCIONARIO.read_text(encoding="utf-8")
    sin_fila = "\n".join(li for li in texto.splitlines() if not li.startswith("| `PlazoMeses` |"))
    assert comparar(leer_tablas(sin_fila), leer_gold("banca")) == [
        "Falta en el diccionario: hecho_desembolso.PlazoMeses"
    ]


def test_cada_medida_del_mapa_de_kpi_existe_en_el_modelo():
    seccion = RUTA_DICCIONARIO.read_text(encoding="utf-8").split(SECCION_KPI)[1]
    citadas = {
        nombre
        for linea in seccion.splitlines()
        if linea.startswith("| K")
        for nombre in PATRON_NOMBRE.findall(linea)
    }
    modelo = {
        medida["citada"] or medida["simple"]
        for medida in PATRON_MEDIDA.finditer(RUTA_MEDIDAS.read_text(encoding="utf-8"))
    }
    assert citadas
    assert sorted(citadas - modelo) == []
