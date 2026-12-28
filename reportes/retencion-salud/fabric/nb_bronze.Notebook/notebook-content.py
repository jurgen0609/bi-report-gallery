# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# MARKDOWN ********************

# # Carga del origen y capa bronze
# Simula cada cierre de mes en la base de RRHH y guarda su foto en `bronze`. Requiere el lakehouse
# predeterminado con los Parquet del generador en `Files/origen`.

# CELL ********************

# MAGIC %%configure -f
# MAGIC {
# MAGIC     "defaultLakehouse": {"name": "lh_retencion"}
# MAGIC }

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

"""Simula cada cierre de mes en el origen y guarda su foto en la capa bronze.

Entradas  : los Parquet del generador en Files/origen del lakehouse predeterminado, y la base SQL.
Salidas   : las tablas rrhh.* del origen y bronze.*, con una fila por registro y carga.
Ejecución : a mano o desde el pipeline, con sus parámetros; recargar un mes lo reemplaza.
"""

from datetime import date

import notebookutils

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

%run nb_lib_origen

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# PARAMETERS CELL ********************

# Servidor y base del origen, de la cadena de conexión de la base SQL.
servidor_origen = ""
base_origen = ""
# Cierres a cargar, en formato AAAA-MM-DD; el primero es la foto de apertura.
fecha_desde = "2021-12-31"
fecha_hasta = "2026-09-30"

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

conexion = {
    "url": f"jdbc:sqlserver://{servidor_origen};databaseName={base_origen};encrypt=true",
    "accessToken": notebookutils.credentials.getToken("https://database.windows.net/"),
}
archivos = "Files/origen"

spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")
for catalogo in CATALOGOS:
    escribir_origen(spark.read.parquet(f"{archivos}/{catalogo}.parquet"), conexion, catalogo)
    leer_origen(spark, conexion, catalogo).write.format("delta").mode("overwrite").saveAsTable(
        f"bronze.{catalogo}"
    )

for referencia in REFERENCIAS:
    filas = spark.read.parquet(f"{archivos}/{referencia}.parquet")
    filas.write.format("delta").mode("overwrite").saveAsTable(f"bronze.{referencia}")

cargas = {tabla: spark.read.parquet(f"{archivos}/carga_{tabla}.parquet") for tabla in MOVIMIENTOS}
for tabla in MOVIMIENTOS:
    cargas[tabla].cache()
desde, hasta = date.fromisoformat(fecha_desde), date.fromisoformat(fecha_hasta)
fechas = sorted(
    fila["FechaCarga"]
    for fila in cargas["persona"].select("FechaCarga").distinct().collect()
    if desde <= fila["FechaCarga"] <= hasta
)
if not fechas:
    raise ValueError(f"No hay cargas entre {fecha_desde} y {fecha_hasta}")

for fecha in fechas:
    for tabla in MOVIMIENTOS:
        escribir_origen(tomar_foto(cargas[tabla], fecha), conexion, tabla)
        escribir_bronze(leer_origen(spark, conexion, tabla), tabla, fecha)
    print(f"Carga {fecha}: origen y bronze escritos")

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
