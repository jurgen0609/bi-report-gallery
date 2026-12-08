"""Pruebas de los literales del overlay «Origen y cifras de control» de Finanzas.

Entradas  : la medida ``HTML Origen`` del PBIP, ``generadores/banca/manifiesto.json`` y la
            consulta ``cifras`` de ``diseno/prototipo/datos.json``.
Salidas   : una prueba por columna escrita en la medida: Python, SQL y la semilla.
"""

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_REPORTE = RAIZ / "reportes" / "finanzas-banca"
RUTA_MEDIDAS = (
    CARPETA_REPORTE / "pbip" / "finanzas-banca.SemanticModel" / "definition" / "tables"
) / "Medidas.tmdl"
# Una fila de la tabla de la medida: orden, descripción, Python, SQL, DAX en vivo y decimales.
PATRON_FILA = re.compile(
    r'\(\s*(?P<orden>\d+),\s*"(?P<descripcion>C\d+ [^"]+)",\s*(?P<python>-?[\d.]+),'
    r"\s*(?P<sql>-?[\d.]+),\s*CALCULATE\(.*REMOVEFILTERS\(\s*MesCierre\s*\)\s*\),"
    r"\s*(?P<decimales>\d+)\s*\)"
)


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def manifiesto():
    return leer_json(RAIZ / "generadores" / "banca" / "manifiesto.json")


@pytest.fixture(scope="module")
def medidas():
    return RUTA_MEDIDAS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def filas(medidas, manifiesto):
    encontradas = [coincidencia.groupdict() for coincidencia in PATRON_FILA.finditer(medidas)]
    codigos = sorted(manifiesto["totales"])
    assert [int(fila["orden"]) for fila in encontradas] == list(range(1, len(codigos) + 1))
    return dict(zip(codigos, encontradas, strict=True))


def test_cada_fila_nombra_la_cifra_de_su_codigo(filas):
    for codigo, fila in filas.items():
        assert fila["descripcion"].startswith(f"C{int(codigo[1:3])} "), codigo


def test_la_columna_python_es_la_del_manifiesto(filas, manifiesto):
    for codigo, fila in filas.items():
        total = manifiesto["totales"][codigo]
        assert Decimal(fila["python"]) == Decimal(total["valor"]), codigo
        assert int(fila["decimales"]) == total["decimales"], codigo


def test_la_columna_sql_es_la_de_dbt_en_el_prototipo(filas):
    datos = leer_json(CARPETA_REPORTE / "diseno" / "prototipo" / "datos.json")
    cifras = {cifra["Codigo"]: cifra["Valor"] for cifra in datos["consultas"]["cifras"]}
    assert set(cifras) == set(filas)
    for codigo, fila in filas.items():
        assert Decimal(fila["sql"]) == Decimal(str(cifras[codigo])), codigo


def test_la_semilla_citada_es_la_del_manifiesto(medidas, manifiesto):
    assert re.findall(r"sintético con semilla (\d+)", medidas) == [str(manifiesto["semilla"])]
