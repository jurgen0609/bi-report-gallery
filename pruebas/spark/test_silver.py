"""Pruebas de los notebooks de bronze y silver contra los datos limpios del generador.

Entradas  : los notebooks versionados y los Parquet que genera la corrida.
Salidas   : una prueba por garantía.
"""

from collections import Counter
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq
import pytest
from conftest import importar_notebook, ubicar_notebook
from pyspark.sql import DataFrame, SparkSession

from herramientas.cuaderno_fabric import leer_como_python

reglas = importar_notebook("nb_reglas_calidad")
origen = importar_notebook("nb_lib_origen")

CORTE = date(2026, 9, 30)


def ordenar(filas: list) -> list[tuple]:
    return sorted((tuple(fila) for fila in filas), key=repr)


def leer_limpia(datos: Path, tabla: str) -> list[tuple]:
    filas = pq.read_table(datos / f"{tabla}.parquet").to_pylist()
    return ordenar([tuple(fila[c] for c in reglas.COLUMNAS[tabla]) for fila in filas])


def leer_cargas(spark: SparkSession, datos: Path) -> dict[str, DataFrame]:
    return {
        tabla: spark.read.parquet(str(datos / f"carga_{tabla}.parquet")).drop("NumeroFila")
        for tabla in reglas.COLUMNAS
    }


@pytest.fixture(scope="module")
def silver(spark: SparkSession, datos: Path) -> dict[str, list]:
    # Corre nb_silver tal como está versionado, sobre un bronze con las 58 cargas.
    spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")
    for tabla, filas in leer_cargas(spark, datos).items():
        filas.write.format("delta").mode("overwrite").saveAsTable(f"bronze.{tabla}")
    for catalogo in (*origen.CATALOGOS, *origen.REFERENCIAS):
        filas = spark.read.parquet(str(datos / f"{catalogo}.parquet"))
        filas.write.format("delta").mode("overwrite").saveAsTable(f"bronze.{catalogo}")
    espacio = {"spark": spark, "display": lambda _filas: None}
    for nombre in ("nb_reglas_calidad", "nb_silver"):
        ruta = ubicar_notebook(nombre)
        exec(compile(leer_como_python(ruta), str(ruta), "exec"), espacio)
    return {
        tabla: spark.table(f"silver.{tabla}").collect() for tabla in (*reglas.COLUMNAS, "hallazgo")
    }


@pytest.mark.parametrize("tabla", ["persona", "contrato", "plaza"])
def test_silver_reconstruye_los_datos_limpios(silver: dict, datos: Path, tabla: str):
    assert ordenar(silver[tabla]) == leer_limpia(datos, tabla)


def test_detecta_cada_error_sembrado(silver: dict, datos: Path):
    sembrados = Counter(pq.read_table(datos / "error.parquet").column("Regla").to_pylist())
    detectados = Counter(fila["Regla"] for fila in silver["hallazgo"])
    assert detectados == sembrados
    assert sum(detectados.values()) == 81


def test_la_carga_del_corte_no_deja_nada_en_cuarentena(silver: dict):
    apartadas = [
        f for f in silver["hallazgo"] if f["FechaCarga"] == CORTE and f["Accion"] == "cuarentena"
    ]
    assert apartadas == []


def armar_persona(spark: SparkSession, filas: list[tuple]) -> DataFrame:
    return spark.createDataFrame(
        filas,
        "FechaCarga date, CodigoPersona string, IdServicio int, IdGrupo int, "
        "FechaIngreso date, FechaSalida date, IdMotivo int",
    )


def armar_contrato(spark: SparkSession, filas: list[tuple]) -> DataFrame:
    return spark.createDataFrame(
        filas,
        "FechaCarga date, IdContrato int, CodigoPersona string, IdTipoContrato int, "
        "FechaInicio date, FechaVencimiento date",
    )


def test_una_clave_repetida_con_datos_distintos_va_a_cuarentena(spark: SparkSession):
    enero = date(2025, 1, 31)
    filas = armar_persona(
        spark,
        [
            (enero, "E1", 1, 1, date(2020, 1, 1), None, None),
            (enero, "E1", 2, 1, date(2020, 1, 1), None, None),
        ],
    )
    _, unicas, hallazgos = reglas.quitar_repetidas(filas, "persona")
    assert unicas.count() == 0
    assert [f["Accion"] for f in hallazgos.collect()] == ["cuarentena", "cuarentena"]


def test_un_contrato_apartado_no_aparta_a_los_que_se_cruzan_con_el(spark: SparkSession):
    enero = date(2025, 1, 31)
    contratos = armar_contrato(
        spark,
        [
            (enero, 1, "E1", 1, date(2024, 1, 1), date(2024, 6, 30)),
            (enero, 2, "E1", 1, date(2024, 6, 1), date(2024, 12, 31)),
            (enero, 3, "E1", 1, date(2024, 9, 1), date(2025, 2, 28)),
        ],
    )
    planilla = spark.createDataFrame([(enero, "E1")], "FechaCarga date, CodigoPersona string")
    limpia, hallazgos = reglas.revisar_contratos(contratos, planilla)
    assert sorted(f["IdContrato"] for f in limpia.collect()) == [1, 3]
    assert [f["Regla"] for f in hallazgos.collect()] == ["R5"]


def test_una_regla_bloquea_desde_el_uno_por_ciento_de_la_carga(spark: SparkSession):
    enero = date(2025, 1, 31)
    filas = [(enero, f"E{n}", 1, 1, date(2020, 1, 1), None, None) for n in range(99)]
    filas.append((enero, "E99", 1, None, date(2020, 1, 1), None, None))
    cargas = {"persona": armar_persona(spark, filas)}
    _, hallazgos = reglas.revisar_personas(cargas["persona"], 7)
    assert reglas.listar_bloqueos(hallazgos, cargas) == [
        "R2 en persona, carga 2025-01-31: 1 de 100"
    ]


def test_recargar_un_mes_no_cambia_el_total(spark: SparkSession, datos: Path):
    spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")
    spark.sql("DROP TABLE IF EXISTS bronze.plaza_recarga")
    cargas = spark.read.parquet(str(datos / "carga_plaza.parquet"))
    totales = []
    for fecha in (date(2026, 8, 31), CORTE, CORTE):
        origen.escribir_bronze(origen.tomar_foto(cargas, fecha), "plaza_recarga", fecha)
        totales.append(spark.table("bronze.plaza_recarga").count())
    assert totales[1] == totales[2] > totales[0]
