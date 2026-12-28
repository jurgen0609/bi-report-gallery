"""Genera el sector educación: el raw de los 4,424 alumnos de UCI 697.

Entradas  : el ZIP de UCI, verificado contra su sha256 (``origen.py``).
Salidas   : ``datos/educacion/alumno.parquet``, una fila por alumno con los encabezados de UCI y
            su número de fila en el archivo, y ``generadores/educacion/manifiesto.json``.
Ejecución : ``.venv/Scripts/python -m generadores.educacion``; reejecutable, reescribe la salida.
"""

import argparse
import logging
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pacsv

from generadores.comun.salida import Tabla, escribir_sector
from generadores.educacion import origen
from generadores.educacion.cifras import COLUMNA_TURNO, calcular_cifras

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATOS = RAIZ / "datos" / "educacion"
CARPETA_ORIGEN = CARPETA_DATOS / "origen"
RUTA_MANIFIESTO = Path(__file__).resolve().parent / "manifiesto.json"
# Semilla de la spec (D17): el raw no sortea nada; la partición del modelo parte de ella.
SEMILLA = 20261213
LICENCIA_ORIGEN = "CC BY 4.0"
COLUMNA_FILA = "Fila"
COLUMNA_OBJETIVO = "Target"
# Encabezados de UCI, en el orden del archivo.
COLUMNAS_ORIGEN = (
    "Marital status",
    "Application mode",
    "Application order",
    "Course",
    COLUMNA_TURNO,
    "Previous qualification",
    "Previous qualification (grade)",
    "Nacionality",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
    "Admission grade",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "Age at enrollment",
    "International",
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
    "Unemployment rate",
    "Inflation rate",
    "GDP",
    COLUMNA_OBJETIVO,
)
COLUMNAS_DECIMALES = frozenset(
    {
        "Previous qualification (grade)",
        "Admission grade",
        "Curricular units 1st sem (grade)",
        "Curricular units 2nd sem (grade)",
        "Unemployment rate",
        "Inflation rate",
        "GDP",
    }
)

logger = logging.getLogger(__name__)


def tipar(columna: str) -> pa.DataType:
    """Da el tipo de una columna de UCI: sin inferencia, los bytes del raw no cambian solos.

    Args:
        columna: encabezado de UCI.

    Returns:
        Texto para el objetivo, decimal de 64 bits para notas e indicadores y entero para el resto.
    """
    if columna == COLUMNA_OBJETIVO:
        return pa.string()
    return pa.float64() if columna in COLUMNAS_DECIMALES else pa.int32()


def leer_alumnos(contenido_csv: bytes) -> pa.Table:
    """Lee ``data.csv`` y le antepone el número de fila.

    Args:
        contenido_csv: bytes del archivo.

    Returns:
        ``Fila`` (desde 1, en el orden del archivo) y las columnas de UCI.

    Raises:
        ValueError: si las columnas no son las esperadas o hay celdas vacías.
    """
    tabla = pacsv.read_csv(
        pa.BufferReader(contenido_csv),
        parse_options=pacsv.ParseOptions(delimiter=";"),
        convert_options=pacsv.ConvertOptions(
            column_types={columna: tipar(columna) for columna in COLUMNAS_ORIGEN},
            strings_can_be_null=True,
        ),
    )
    if tuple(tabla.column_names) != COLUMNAS_ORIGEN:
        sobran = sorted(set(tabla.column_names) - set(COLUMNAS_ORIGEN))
        faltan = sorted(set(COLUMNAS_ORIGEN) - set(tabla.column_names))
        raise ValueError(f"Columnas inválidas en data.csv: sobran {sobran}, faltan {faltan}")
    vacias = [nombre for nombre in tabla.column_names if tabla[nombre].null_count]
    if vacias:
        raise ValueError(f"Celdas vacías en data.csv: {vacias}")
    filas = pa.array(range(1, tabla.num_rows + 1), pa.int32())
    return tabla.add_column(0, COLUMNA_FILA, filas)


def generar(carpeta: Path, ruta_manifiesto: Path, carpeta_origen: Path) -> dict:
    """Genera el raw y el manifiesto del sector.

    Args:
        carpeta: destino del Parquet.
        ruta_manifiesto: destino del manifiesto.
        carpeta_origen: donde queda la copia verificada del ZIP.

    Returns:
        El manifiesto.
    """
    alumnos = leer_alumnos(origen.obtener_csv(carpeta_origen))
    return escribir_sector(
        "educacion",
        SEMILLA,
        [Tabla("alumno", alumnos, [COLUMNA_FILA])],
        calcular_cifras(alumnos, len(COLUMNAS_ORIGEN)),
        carpeta,
        ruta_manifiesto,
        extras={
            "origen": {
                "url": origen.URL_ORIGEN,
                "sha256_zip": origen.HUELLA_ZIP.sha256,
                "sha256_csv": origen.HUELLA_CSV.sha256,
                "licencia": LICENCIA_ORIGEN,
            }
        },
    )


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: genera el sector educación.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al terminar.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--salida", type=Path, default=CARPETA_DATOS)
    parser.add_argument("--manifiesto", type=Path, default=RUTA_MANIFIESTO)
    parser.add_argument("--origen", type=Path, default=CARPETA_ORIGEN)
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    manifiesto = generar(opciones.salida, opciones.manifiesto, opciones.origen)
    for archivo in manifiesto["archivos"]:
        logger.info("Escritas %d filas en %s", archivo["filas"], archivo["nombre"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
