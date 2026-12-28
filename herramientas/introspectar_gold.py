"""Lee el esquema de los Parquet de una carpeta de gold para generar un modelo semántico.

Entradas  : los ``.parquet`` de la carpeta indicada, como ``gold/muestra``; ``--omitir`` deja fuera
            los que no entran al modelo.
Salidas   : el JSON de columnas que consume el generador de PBIP en ``columnasDe``:
            ``tablas.<archivo sin extensión>``, con ``nombre`` y ``dataType`` de TMDL por columna.
Ejecución : ``.venv/Scripts/python -m herramientas.introspectar_gold --carpeta gold/muestra
            --salida reportes/<reporte>/modelo/columnas.json``; reejecutable.
"""

import argparse
import json
import logging
from collections.abc import Collection
from pathlib import Path

import duckdb

# Tipo de DuckDB, sin precisión, a dataType de TMDL. UBIGINT y HUGEINT quedan fuera: no caben en
# int64.
TIPOS_TMDL = {
    "TINYINT": "int64",
    "SMALLINT": "int64",
    "INTEGER": "int64",
    "BIGINT": "int64",
    "UTINYINT": "int64",
    "USMALLINT": "int64",
    "UINTEGER": "int64",
    "FLOAT": "double",
    "DOUBLE": "double",
    "DATE": "dateTime",
    "TIMESTAMP": "dateTime",
    "VARCHAR": "string",
    "BOOLEAN": "boolean",
}
# El número decimal fijo de Power BI guarda 4 decimales: con más escala, la columna va como double.
ESCALA_MAXIMA_DECIMAL = 4

logger = logging.getLogger(__name__)


class TipoSinMapaError(Exception):
    """Una columna del gold tiene un tipo que no tiene equivalente declarado en TMDL."""


def mapear_tipo(tipo: str) -> str | None:
    """Traduce un tipo de DuckDB al dataType de TMDL.

    Args:
        tipo: el tipo como lo escribe DuckDB, como ``DECIMAL(12,2)``.

    Returns:
        El dataType, o None si el tipo no tiene mapa.
    """
    nombre, _, precision = tipo.partition("(")
    if nombre == "DECIMAL":
        escala = int(precision.rstrip(")").split(",")[1])
        return "decimal" if escala <= ESCALA_MAXIMA_DECIMAL else "double"
    return TIPOS_TMDL.get(nombre)


def leer_columnas(ruta: Path) -> list[dict[str, str]]:
    """Lee las columnas de un Parquet en el orden del archivo.

    Args:
        ruta: el archivo ``.parquet``.

    Returns:
        Una entrada por columna, con ``nombre`` y ``dataType``.

    Raises:
        TipoSinMapaError: si una columna tiene un tipo sin mapa.
    """
    with duckdb.connect() as conexion:
        relacion = conexion.read_parquet(str(ruta))
        esquema = list(zip(relacion.columns, relacion.types, strict=True))
    columnas = []
    for nombre, tipo in esquema:
        data_type = mapear_tipo(str(tipo))
        if data_type is None:
            raise TipoSinMapaError(f"Tipo sin mapa en {ruta.stem}.{nombre}: {tipo}")
        columnas.append({"nombre": nombre, "dataType": data_type})
    return columnas


def introspectar(
    carpeta: Path, omitir: Collection[str] = ()
) -> dict[str, dict[str, list[dict[str, str]]]]:
    """Arma el esquema de todos los Parquet de una carpeta.

    Args:
        carpeta: carpeta del gold de un reporte.
        omitir: archivos, sin extensión, que no entran al modelo.

    Returns:
        ``{"tablas": {<archivo sin extensión>: columnas}}``, en orden de nombre.

    Raises:
        FileNotFoundError: si la carpeta no tiene ningún ``.parquet``.
        TipoSinMapaError: si una columna tiene un tipo sin mapa.
    """
    archivos = sorted(ruta for ruta in carpeta.glob("*.parquet") if ruta.stem not in omitir)
    if not archivos:
        raise FileNotFoundError(f"No hay archivos .parquet en {carpeta.as_posix()}")
    return {"tablas": {ruta.stem: leer_columnas(ruta) for ruta in archivos}}


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: escribe el JSON de columnas de una carpeta de gold.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al escribir el archivo.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--carpeta", type=Path, required=True, help="carpeta con los .parquet")
    parser.add_argument("--salida", type=Path, required=True, help="JSON de columnas a escribir")
    parser.add_argument(
        "--omitir", action="append", default=[], help="tabla que no entra al modelo (repetible)"
    )
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    esquema = introspectar(opciones.carpeta, opciones.omitir)
    opciones.salida.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(esquema, ensure_ascii=False, indent=2) + "\n"
    # newline vacío no traduce los saltos: el archivo versionado queda en LF también en Windows.
    opciones.salida.write_text(texto, encoding="utf-8", newline="")
    logger.info("Escritas %d tablas en %s", len(esquema["tablas"]), opciones.salida.as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
