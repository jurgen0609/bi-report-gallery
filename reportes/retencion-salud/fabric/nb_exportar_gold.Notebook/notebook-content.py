# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# MARKDOWN ********************

# # Export de gold
# Escribe cada tabla de gold como Parquet en `Files/gold` del lakehouse predeterminado y las junta
# en `Files/gold.zip`. El repo versiona esos archivos, que siguen cuando vence la capacidad.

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

"""Exporta las tablas de gold a Parquet, ordenadas por su grano.

Entradas  : las tablas gold.* del Warehouse wh_retencion.
Salidas   : un Parquet por tabla en Files/gold y Files/gold.zip con todos.
Ejecución : a mano, después de gold.CargarGold; reejecutable.
"""

import shutil
from pathlib import Path

import com.microsoft.spark.fabric  # noqa: F401

CARPETA = Path("/lakehouse/default/Files/gold")
ORDEN_POR_TABLA = {
    "dim_fecha": ["IdFecha"],
    "dim_servicio": ["IdServicio"],
    "dim_grupo": ["IdGrupo"],
    "dim_persona": ["CodigoPersona"],
    "dim_antiguedad": ["IdAntiguedad"],
    "dim_motivo": ["IdMotivo"],
    "hecho_movimiento": ["Fecha", "CodigoPersona", "TipoMovimiento"],
    "hecho_dotacion_mes": ["IdFecha", "CodigoPersona"],
    "hecho_plaza": ["IdPlaza"],
    "hecho_contrato": ["IdContrato", "FechaInicio"],
    "aviso_calidad": ["Regla", "FechaCierre"],
}

CARPETA.mkdir(parents=True, exist_ok=True)
for tabla, orden in ORDEN_POR_TABLA.items():
    filas = spark.read.synapsesql(f"wh_retencion.gold.{tabla}").toPandas()
    filas.sort_values(orden).to_parquet(CARPETA / f"{tabla}.parquet", index=False)
    print(f"Exportadas {len(filas)} filas de gold.{tabla}")
shutil.make_archive(str(CARPETA), "zip", CARPETA)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
