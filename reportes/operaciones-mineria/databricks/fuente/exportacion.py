"""Exporta las tablas de gold a un Parquet cada una, con sus filas en un orden fijo.

Entradas  : el catálogo y esquema, y la carpeta de destino, como argumentos.
Salidas   : ``<carpeta>/<tabla>.parquet`` por cada tabla de gold.
Ejecución : última tarea del job de carga; solo corre si la conciliación cuadra. Reescribe todo.
"""

import logging
import sys
from pathlib import Path

import esquema
import pyarrow.parquet as pq
from pyspark.sql import DataFrame, SparkSession

logger = logging.getLogger(__name__)


def exportar(tablas: dict[str, DataFrame], destino: Path) -> None:
    """Escribe cada tabla en un archivo.

    Args:
        tablas: las tablas por su nombre.
        destino: carpeta de los Parquet; se crea si no existe.
    """
    # Se leen todas antes de escribir: si una falla, queda entera la exportación anterior.
    leidas = {nombre: tabla.orderBy(tabla.columns).toArrow() for nombre, tabla in tablas.items()}
    destino.mkdir(parents=True, exist_ok=True)
    for nombre, tabla in leidas.items():
        pq.write_table(tabla, destino / f"{nombre}.parquet", compression="zstd")
        logger.info("Exportadas %d filas de %s", tabla.num_rows, nombre)


def main() -> None:
    """Punto de entrada: exporta las tablas de gold del catálogo indicado."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    spark = SparkSession.builder.getOrCreate()
    origen, destino = sys.argv[1], Path(sys.argv[2])
    exportar({nombre: spark.table(f"{origen}.{nombre}") for nombre in esquema.CLAVES}, destino)


if __name__ == "__main__":
    main()
