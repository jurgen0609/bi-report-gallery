"""Lee los alumnos al corte, los parte en entrenamiento y prueba y exige la partición de la spec.

Entradas  : las vistas ``stg_alumno`` y ``educacion_dim_carrera`` de ``datos/galeria.duckdb``.
Salidas   : los alumnos ordenados por ``id_alumno``, sus dos partes y la huella de los ids.
"""

import hashlib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pyarrow as pa
from sklearn.model_selection import train_test_split

from ml.desercion import ParadaModeloError
from ml.desercion.variables import exigir_lista_blanca

FRACCION_PRUEBA = 0.2
# Cifra de control C5: alumnos y abandonos de cada parte.
PARTICION_PRUEBA = (885, 284)
PARTICION_ENTRENAMIENTO = (3539, 1137)
ABANDONO = "Dropout"


@dataclass(frozen=True)
class Alumnos:
    """Alumnos al corte, una posición por alumno en cada columna.

    Attributes:
        columnas: cada columna de ``stg_alumno`` por su nombre.
    """

    columnas: dict[str, np.ndarray]

    def __len__(self) -> int:
        """Devuelve la cantidad de alumnos."""
        return len(self.columnas["id_alumno"])

    @property
    def ids(self) -> np.ndarray:
        """Los ``id_alumno`` como texto."""
        return self.columnas["id_alumno"]

    @property
    def abandona(self) -> np.ndarray:
        """El objetivo: 1 si el alumno abandonó, 0 si no."""
        return (self.columnas["situacion_final"] == ABANDONO).astype(np.int64)

    def armar_matriz(self, variables: Sequence[str]) -> np.ndarray:
        """Arma la matriz de features, en el orden pedido.

        Args:
            variables: columnas de la lista blanca.

        Returns:
            Una fila por alumno y una columna por variable.

        Raises:
            FugaError: si una columna no está en la lista blanca.
        """
        exigir_lista_blanca(variables)
        return np.column_stack([self.columnas[v].astype(np.float64) for v in variables])

    def tomar(self, indices: np.ndarray) -> "Alumnos":
        """Devuelve los alumnos de unas posiciones.

        Args:
            indices: posiciones, en el orden en que se quieren.

        Returns:
            Los alumnos elegidos.
        """
        return Alumnos({nombre: valores[indices] for nombre, valores in self.columnas.items()})


def armar_alumnos(tabla: pa.Table) -> Alumnos:
    """Convierte la tabla de ``stg_alumno`` en alumnos ordenados por id (D25).

    Args:
        tabla: las filas, en cualquier orden.

    Returns:
        Los alumnos, por ``id_alumno``.
    """
    columnas = {nombre: np.asarray(tabla[nombre].to_pylist()) for nombre in tabla.column_names}
    alumnos = Alumnos(columnas)
    return alumnos.tomar(np.argsort(alumnos.ids, kind="stable"))


def leer_tablas(ruta_base: Path, raiz: Path) -> tuple[Alumnos, dict[int, str]]:
    """Lee los alumnos y el nombre de cada carrera.

    Args:
        ruta_base: la base DuckDB que deja ``dbt run``.
        raiz: raíz del repo: las vistas leen Parquet con rutas relativas a ella.

    Returns:
        Los alumnos y la carrera en español de cada código.
    """
    configuracion = {"file_search_path": str(raiz)}
    with duckdb.connect(str(ruta_base), read_only=True, config=configuracion) as conexion:
        tabla = conexion.sql("SELECT * FROM stg_alumno").to_arrow_table()
        carreras = conexion.execute(
            "SELECT CodigoCarrera, Carrera FROM educacion_dim_carrera"
        ).fetchall()
    return armar_alumnos(tabla), dict(carreras)


def partir(alumnos: Alumnos, semilla: int) -> tuple[Alumnos, Alumnos]:
    """Parte 80/20 estratificado por abandono (decisión 5).

    Args:
        alumnos: todos, ordenados por id.
        semilla: semilla de la spec (D17).

    Returns:
        Entrenamiento y prueba, cada uno ordenado otra vez por id (D25).
    """
    entrenamiento, prueba = train_test_split(
        np.arange(len(alumnos)),
        test_size=FRACCION_PRUEBA,
        stratify=alumnos.abandona,
        random_state=semilla,
    )
    return alumnos.tomar(np.sort(entrenamiento)), alumnos.tomar(np.sort(prueba))


def exigir_particion(entrenamiento: Alumnos, prueba: Alumnos) -> None:
    """Exige la cifra de control C5.

    Args:
        entrenamiento: la parte de entrenamiento.
        prueba: la parte de prueba.

    Raises:
        ParadaModeloError: si los alumnos o los abandonos de una parte no son los de la spec.
    """
    medida = [(len(parte), int(parte.abandona.sum())) for parte in (entrenamiento, prueba)]
    esperada = [PARTICION_ENTRENAMIENTO, PARTICION_PRUEBA]
    if medida != esperada:
        raise ParadaModeloError(f"Partición inválida (C5): {medida}, se esperaba {esperada}")


def calcular_huella_ids(alumnos: Alumnos) -> str:
    """Calcula la huella de la lista ordenada de ids (C11).

    Args:
        alumnos: los de la prueba.

    Returns:
        El sha256 en hexadecimal de los ids, uno por línea.
    """
    lista = "\n".join(sorted(alumnos.ids.tolist()))
    return hashlib.sha256(lista.encode("utf-8")).hexdigest()
