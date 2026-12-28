"""Cuadra el gold de Producción de mina, exportado de Databricks, con sus cifras de control.

Entradas  : los Parquet de reportes/operaciones-mineria/gold, la consulta control.sql del
            prototipo, las consultas de qa/gold y el manifiesto del sector minería.
Salidas   : una prueba por garantía.
Ejecución : con pytest, sin Databricks ni Docker.
"""

import json
from collections.abc import Iterator
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from herramientas.extraer_referencia import abrir_parquet

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_REPORTE = RAIZ / "reportes" / "operaciones-mineria"
CONSULTA_CIFRAS = CARPETA_REPORTE / "qa" / "referencia" / "consultas" / "control.sql"
CONSULTAS_SIN_FILAS = sorted((CARPETA_REPORTE / "qa" / "gold").glob("*.sql"))
MANIFIESTO = json.loads((RAIZ / "generadores/mineria/manifiesto.json").read_text(encoding="utf-8"))
# Las cifras que la spec fija a mano, en su sección 9: no dependen de la simulación.
FIJADAS = {
    "c01_plan_turno_t": "76800",
    "c01_plan_turno_p01_t": "19200",
    "c01_plan_turno_p02_t": "19200",
    "c01_plan_turno_p03_t": "19200",
    "c01_plan_turno_p04_t": "19200",
    "c02_plan_corte_t": "44800",
    "c02_plan_corte_p01_t": "11200",
    "c02_plan_corte_p02_t": "11200",
    "c02_plan_corte_p03_t": "11200",
    "c02_plan_corte_p04_t": "11200",
    "c03_calendario_menor_min": "720",
    "c03_calendario_mayor_min": "720",
    "c03_calendario_periodo_min": "544320",
    "c04_plan_periodo_t": "2073600",
    "c06_equipos_turno_incompletos": "0",
    "c07_voladura_min": "1080",
    "c07_detencion_corte_min": "48",
    "c07_cambio_frente_corte_min": "30",
    "c07_limpieza_min": "20",
    "c07_mantenimiento_min": "720",
    "c07_refrigerio_min": "690",
    "c08_disponibilidad_corte_pct": "95.83",
    "c09_uso_corte_pct": "92.86",
    "c10_filas": "4",
}


@pytest.fixture(scope="module")
def gold() -> Iterator[duckdb.DuckDBPyConnection]:
    """Base en memoria con una vista por cada tabla de gold."""
    with abrir_parquet(RAIZ, "reportes/operaciones-mineria/gold") as conexion:
        yield conexion


@pytest.fixture(scope="module")
def cifras(gold: duckdb.DuckDBPyConnection) -> dict[str, Decimal]:
    return dict(gold.execute(CONSULTA_CIFRAS.read_text(encoding="utf-8")).fetchall())


def test_las_cifras_calculadas_desde_gold_son_las_del_manifiesto(cifras: dict):
    totales = {codigo: Decimal(total["valor"]) for codigo, total in MANIFIESTO["totales"].items()}
    assert cifras == totales


def test_las_cifras_fijadas_en_la_spec_no_se_mueven(cifras: dict):
    assert {codigo: cifras[codigo] for codigo in FIJADAS} == {
        codigo: Decimal(valor) for codigo, valor in FIJADAS.items()
    }


def test_las_cifras_de_la_simulacion_caen_en_su_rango(cifras: dict):
    fuera = [
        codigo
        for codigo, rango in MANIFIESTO["rangos"].items()
        if not Decimal(rango["minimo"]) <= cifras[codigo] <= Decimal(rango["maximo"])
    ]
    assert fuera == []


@pytest.mark.parametrize("ruta", CONSULTAS_SIN_FILAS, ids=lambda ruta: ruta.stem)
def test_la_consulta_de_control_no_devuelve_filas(gold: duckdb.DuckDBPyConnection, ruta: Path):
    assert gold.execute(ruta.read_text(encoding="utf-8")).fetchall() == []
