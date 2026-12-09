"""Pruebas de los literales del overlay «Origen y cifras de control» de cada reporte.

Entradas  : la medida ``HTML Origen`` del PBIP, ``generadores/<sector>/manifiesto.json`` y la
            consulta de cifras de ``diseno/prototipo/datos.json``, de ``finanzas-banca`` y de
            ``operaciones-mineria``.
Salidas   : una prueba por columna escrita en la medida y por reporte: Python, SQL y la semilla.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Reporte:
    """Lo que cambia de un reporte a otro: carpetas, tabla desconectada y consulta de cifras."""

    nombre: str
    sector: str
    # Tabla desconectada que la columna DAX en vivo ignora con REMOVEFILTERS.
    tabla_desconectada: str
    # Consulta de ``datos.json`` con las cifras de control de dbt.
    consulta_cifras: str

    @property
    def carpeta(self) -> Path:
        return RAIZ / "reportes" / self.nombre

    @property
    def ruta_medidas(self) -> Path:
        carpeta_modelo = self.carpeta / "pbip" / f"{self.nombre}.SemanticModel"
        return carpeta_modelo / "definition" / "tables" / "Medidas.tmdl"

    @property
    def patron_fila(self) -> re.Pattern[str]:
        # Una fila de la tabla de la medida: orden, descripción, Python, SQL, DAX y decimales.
        return re.compile(
            r'\(\s*(?P<orden>\d+),\s*"(?P<descripcion>C\d+ [^"]+)",\s*(?P<python>-?[\d.]+),'
            rf"\s*(?P<sql>-?[\d.]+),\s*CALCULATE\(.*REMOVEFILTERS\(\s*{self.tabla_desconectada}\s*\)\s*\),"
            r"\s*(?P<decimales>\d+)\s*\)"
        )


REPORTES = [
    Reporte("finanzas-banca", "banca", tabla_desconectada="MesCierre", consulta_cifras="cifras"),
    Reporte(
        "operaciones-mineria", "mineria", tabla_desconectada="Corte", consulta_cifras="control"
    ),
]


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture(params=REPORTES, ids=lambda reporte: reporte.nombre, scope="module")
def reporte(request) -> Reporte:
    return request.param


@pytest.fixture(scope="module")
def manifiesto(reporte):
    return leer_json(RAIZ / "generadores" / reporte.sector / "manifiesto.json")


@pytest.fixture(scope="module")
def medidas(reporte):
    return reporte.ruta_medidas.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def filas(reporte, medidas, manifiesto):
    encontradas = [c.groupdict() for c in reporte.patron_fila.finditer(medidas)]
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


def test_la_columna_sql_es_la_de_dbt_en_el_prototipo(reporte, filas):
    datos = leer_json(reporte.carpeta / "diseno" / "prototipo" / "datos.json")
    cifras = {c["Codigo"]: c["Valor"] for c in datos["consultas"][reporte.consulta_cifras]}
    assert set(cifras) == set(filas)
    for codigo, fila in filas.items():
        assert Decimal(fila["sql"]) == Decimal(str(cifras[codigo])), codigo


def test_la_semilla_citada_es_la_del_manifiesto(medidas, manifiesto):
    assert re.findall(r"con semilla (\d+)", medidas) == [str(manifiesto["semilla"])]
