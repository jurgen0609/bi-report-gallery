# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# MARKDOWN ********************

# # Capa silver
# Aplica las reglas de calidad y arma la historia de contratos. Si una regla bloqueante llega a su
# umbral, no escribe y queda publicado lo anterior.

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

"""Recalcula la capa silver con todas las cargas de bronze.

Entradas  : las tablas bronze.* del lakehouse predeterminado.
Salidas   : silver.persona, silver.contrato, silver.plaza, sus catálogos y silver.hallazgo, con
            una fila por detección.
Ejecución : a mano o desde el pipeline, después de nb_bronze; reejecutable.
"""

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

%run nb_reglas_calidad

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
cargas = {tabla: spark.table(f"bronze.{tabla}") for tabla in COLUMNAS}
motivos = spark.table("bronze.motivo")

revision = revisar_cargas(cargas["persona"], cargas["contrato"], cargas["plaza"], motivos.count())
revision["hallazgo"].cache()

bloqueos = listar_bloqueos(revision["hallazgo"], cargas)
if bloqueos:
    raise ValueError("Carga bloqueada por calidad: " + "; ".join(bloqueos))

for tabla, filas in revision.items():
    filas.write.format("delta").mode("overwrite").saveAsTable(f"silver.{tabla}")
for catalogo in ("servicio", "grupo", "motivo", "tipo_contrato", "calendario", "antiguedad"):
    spark.table(f"bronze.{catalogo}").write.format("delta").mode("overwrite").saveAsTable(
        f"silver.{catalogo}"
    )

display(revision["hallazgo"].groupBy("Regla", "Accion").count().orderBy("Regla"))

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
