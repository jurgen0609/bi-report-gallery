"""Prueba el diccionario de cada sector contra su gold.

Entradas  : ``docs/diccionario/<sector>.md`` y los Parquet de gold del sector.
Salidas   : falla si el diccionario omite una columna o nombra una que no existe.
"""

import re
from pathlib import Path

import pyarrow.parquet as pq
import pytest

RAIZ = Path(__file__).resolve().parents[2]
SECTORES = ("banca", "mineria", "educacion", "salud")
# El gold que sale de Fabric o de Databricks vive con su reporte; el resto, en gold/<sector>.
CARPETAS_GOLD = {
    "mineria": "reportes/operaciones-mineria/gold",
    "salud": "reportes/retencion-salud/gold",
}
RUTA_DICCIONARIO = RAIZ / "docs/diccionario/banca.md"
PATRON_TABLA = re.compile(r"^## `(?P<tabla>(?:dim|hecho|aviso)_\w+)`$")
PATRON_COLUMNA = re.compile(r"^\| `(?P<columna>\w+)` \|")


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
    # Solo los nombres: una tabla vacía exportada de Fabric no lleva el tipo de sus columnas.
    carpeta = RAIZ / CARPETAS_GOLD.get(sector, f"gold/{sector}")
    return {ruta.stem: pq.read_schema(ruta).names for ruta in sorted(carpeta.glob("*.parquet"))}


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
