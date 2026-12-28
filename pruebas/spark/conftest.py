"""Sesión de Spark con Delta para las pruebas de Fabric y de Databricks.

Entradas  : ``pyspark`` y ``delta-spark`` del grupo ``spark``, y Java 21.
Salidas   : la sesión, los datos generados y la carga de los notebooks versionados.
Ejecución : en la imagen de ``herramientas/spark/Dockerfile`` o en el job ``fabric`` del CI.
"""

import importlib.util
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

pytest.importorskip("pyspark")

from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

from generadores.salud.__main__ import generar
from generadores.salud.parametros import cargar_parametros

CARPETA_REPORTES = Path(__file__).resolve().parents[2] / "reportes"
CARPETA_FABRIC = CARPETA_REPORTES / "retencion-salud" / "fabric"
# Los módulos de Databricks se importan entre sí por su nombre, como dentro del pipeline.
sys.path.insert(0, str(CARPETA_REPORTES / "operaciones-mineria" / "databricks" / "fuente"))


def ubicar_notebook(nombre: str) -> Path:
    """Devuelve el archivo de un notebook versionado."""
    return CARPETA_FABRIC / f"{nombre}.Notebook" / "notebook-content.py"


def importar_notebook(nombre: str) -> ModuleType:
    """Importa un notebook que solo define funciones."""
    especificacion = importlib.util.spec_from_file_location(nombre, ubicar_notebook(nombre))
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


@pytest.fixture(scope="session")
def spark(tmp_path_factory: pytest.TempPathFactory) -> Iterator[SparkSession]:
    """Sesión local de Spark con Delta, una por corrida."""
    constructor = (
        SparkSession.builder.master("local[*]")
        # Los 27 turnos de la mina no entran en la memoria que Spark toma por defecto.
        .config("spark.driver.memory", "6g")
        .config("spark.sql.warehouse.dir", str(tmp_path_factory.mktemp("warehouse")))
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.enabled", "false")
    )
    sesion = configure_spark_with_delta_pip(constructor).getOrCreate()
    yield sesion
    sesion.stop()


@pytest.fixture(scope="session")
def datos(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Carpeta con los Parquet que genera la corrida."""
    carpeta = tmp_path_factory.mktemp("salud")
    generar(cargar_parametros()["sector"]["semilla"], carpeta, carpeta / "manifiesto.json")
    return carpeta
