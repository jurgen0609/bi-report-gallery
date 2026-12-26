# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

"""Escribe la foto mensual en el sistema de origen y la extrae a la capa bronze.

Entradas  : los Parquet del generador y la base SQL del origen, por JDBC.
Salidas   : las tablas rrhh.* del origen y bronze.*, con una fila por registro y carga.
Ejecución : solo define funciones; lo llama nb_bronze con %run. Recargar un mes lo reemplaza.
"""

from datetime import date

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

MOVIMIENTOS = ("persona", "contrato", "plaza")
CATALOGOS = ("servicio", "grupo", "motivo", "tipo_contrato")


def leer_origen(spark: SparkSession, conexion: dict[str, str], tabla: str) -> DataFrame:
    """Lee una tabla del sistema de origen.

    Args:
        spark: la sesión.
        conexion: opciones JDBC, con la URL y la credencial.
        tabla: nombre sin esquema.

    Returns:
        Las filas, sin la clave técnica.
    """
    filas = spark.read.format("jdbc").options(**conexion, dbtable=f"rrhh.{tabla}").load()
    return filas.drop("IdFila")


def escribir_origen(filas: DataFrame, conexion: dict[str, str], tabla: str) -> None:
    """Reemplaza el contenido de una tabla del origen, que guarda solo el estado actual.

    Args:
        filas: el estado nuevo.
        conexion: opciones JDBC.
        tabla: nombre sin esquema.
    """
    opciones = {**conexion, "dbtable": f"rrhh.{tabla}", "truncate": "true"}
    filas.write.format("jdbc").options(**opciones).mode("overwrite").save()


def tomar_foto(cargas: DataFrame, fecha: date) -> DataFrame:
    """Devuelve el estado del origen en un fin de mes.

    Args:
        cargas: un Parquet carga_* del generador.
        fecha: fin de mes.

    Returns:
        Las filas de esa carga, sin las columnas técnicas del generador.
    """
    foto = cargas.where(F.col("FechaCarga") == F.lit(fecha))
    return foto.orderBy("NumeroFila").drop("FechaCarga", "NumeroFila")


def escribir_bronze(filas: DataFrame, tabla: str, fecha: date) -> None:
    """Guarda una carga en bronze y reemplaza la que hubiera de la misma fecha.

    Args:
        filas: la foto extraída del origen.
        tabla: persona, contrato o plaza.
        fecha: fin de mes de la carga.
    """
    escritor = filas.withColumn("FechaCarga", F.lit(fecha)).write.format("delta")
    destino = f"bronze.{tabla}"
    if filas.sparkSession.catalog.tableExists(destino):
        escritor = escritor.option("replaceWhere", f"FechaCarga = DATE'{fecha.isoformat()}'")
    escritor.mode("overwrite").saveAsTable(destino)


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
