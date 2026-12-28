"""Escribe las tablas de un sector en Parquet y su manifiesto de huellas y cifras de control.

Entradas  : las tablas con su clave y los totales esperados que calcula el generador.
Salidas   : ``<carpeta>/<tabla>.parquet``, ordenado por clave y comprimido con zstd, y el
            manifiesto JSON con la semilla, el sha256 de cada archivo y los totales.
"""

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

# Fijados porque cambian los bytes: un valor por defecto de la librería puede moverse.
NIVEL_ZSTD = 9
FILAS_POR_GRUPO = 131_072
VERSION_PARQUET = "2.6"


@dataclass(frozen=True)
class Tabla:
    """Tabla que un generador entrega.

    Attributes:
        nombre: nombre del archivo, sin extensión.
        datos: las filas.
        clave: columnas que identifican una fila y fijan el orden.
    """

    nombre: str
    datos: pa.Table
    clave: Sequence[str]


def armar_decimal(unidades: np.ndarray, precision: int, escala: int) -> pa.Array:
    """Arma una columna decimal a partir de sus enteros sin escala, sin pasar por ``Decimal``.

    Args:
        unidades: el valor de cada fila multiplicado por ``10 ** escala``.
        precision: dígitos totales del tipo.
        escala: decimales del tipo.

    Returns:
        El arreglo ``decimal128(precision, escala)``.
    """
    enteros = np.ascontiguousarray(unidades, dtype="<i8")
    # decimal128 ocupa 16 bytes en orden little-endian: la mitad alta repite el signo.
    mitades = np.column_stack([enteros, enteros >> 63]).astype("<i8")
    return pa.Array.from_buffers(
        pa.decimal128(precision, escala), len(enteros), [None, pa.py_buffer(mitades.tobytes())]
    )


def leer_unidades(columna: pa.ChunkedArray | pa.Array) -> np.ndarray:
    """Devuelve los enteros sin escala de una columna ``decimal128`` sin nulos.

    Args:
        columna: la columna.

    Returns:
        Un entero de 64 bits por fila.
    """
    arreglo = columna.combine_chunks() if isinstance(columna, pa.ChunkedArray) else columna
    mitades = np.frombuffer(arreglo.buffers()[1], dtype="<i8")
    return mitades[2 * arreglo.offset : 2 * (arreglo.offset + len(arreglo)) : 2].copy()


def ordenar_por_clave(tabla: Tabla) -> pa.Table:
    """Ordena las filas por la clave y exige que la clave no se repita.

    Args:
        tabla: la tabla.

    Returns:
        Las filas ordenadas.

    Raises:
        ValueError: si la clave se repite, porque el orden dejaría de ser único.
    """
    claves = list(tabla.clave)
    distintas = tabla.datos.group_by(claves).aggregate([]).num_rows
    if distintas != tabla.datos.num_rows:
        raise ValueError(f"Clave inválida en {tabla.nombre}: se repite {', '.join(claves)}")
    indices = pc.sort_indices(tabla.datos, sort_keys=[(clave, "ascending") for clave in claves])
    return tabla.datos.take(indices).combine_chunks()


def calcular_sha256(ruta: Path) -> str:
    """Calcula la huella de un archivo.

    Args:
        ruta: el archivo.

    Returns:
        El sha256 en hexadecimal.
    """
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def formatear_totales(totales: Mapping[str, int | Decimal]) -> dict[str, dict[str, object]]:
    """Deja las cifras de control con la forma del manifiesto.

    Args:
        totales: cada cifra por su código.

    Returns:
        Por código, en orden, el valor como texto y sus decimales: un decimal en coma flotante
        perdería céntimos.
    """
    return {
        codigo: {"valor": str(valor), "decimales": max(-Decimal(valor).as_tuple().exponent, 0)}
        for codigo, valor in sorted(totales.items())
    }


def escribir_sector(
    sector: str,
    semilla: int,
    tablas: Sequence[Tabla],
    totales: Mapping[str, int | Decimal],
    carpeta: Path,
    ruta_manifiesto: Path,
    extras: Mapping[str, object] | None = None,
) -> dict:
    """Escribe las tablas y el manifiesto de un sector.

    Args:
        sector: nombre del sector.
        semilla: semilla usada.
        tablas: tablas a escribir.
        totales: cifras de control que el generador calcula por su cuenta, por código.
        carpeta: destino de los Parquet.
        ruta_manifiesto: destino del manifiesto, que se versiona.
        extras: secciones propias del sector que se suman al manifiesto.

    Returns:
        El manifiesto escrito.
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    archivos = []
    for tabla in sorted(tablas, key=lambda t: t.nombre):
        ruta = carpeta / f"{tabla.nombre}.parquet"
        pq.write_table(
            ordenar_por_clave(tabla),
            ruta,
            compression="zstd",
            compression_level=NIVEL_ZSTD,
            row_group_size=FILAS_POR_GRUPO,
            version=VERSION_PARQUET,
        )
        archivos.append(
            {
                "nombre": ruta.name,
                "filas": tabla.datos.num_rows,
                "clave": list(tabla.clave),
                "sha256": calcular_sha256(ruta),
            }
        )
    manifiesto = {
        "sector": sector,
        "semilla": semilla,
        "archivos": archivos,
        "totales": formatear_totales(totales),
        **(extras or {}),
    }
    ruta_manifiesto.parent.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n"
    ruta_manifiesto.write_text(texto, encoding="utf-8", newline="")
    return manifiesto
