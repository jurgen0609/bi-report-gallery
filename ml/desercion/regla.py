"""Aplica la regla simple, la línea base contra la que entra el modelo (D8).

Entradas  : las unidades del primer semestre y la pensión de cada alumno.
Salidas   : el nivel de cada alumno (2, 1 o 0 condiciones) y el puntaje que ordena su lista.
"""

import numpy as np

from ml.desercion.datos import Alumnos

# Mayor que cualquier cantidad de unidades: el nivel pesa más que las aprobadas.
PESO_NIVEL = 1000


def marcar_bajo_mitad(alumnos: Alumnos) -> np.ndarray:
    """Marca a quien aprobó menos de la mitad de lo inscrito o no inscribió nada (D30).

    Args:
        alumnos: los de la muestra.

    Returns:
        Un booleano por alumno.
    """
    inscritas = alumnos.columnas["unidades_inscritas_s1"]
    aprobadas = alumnos.columnas["unidades_aprobadas_s1"]
    return (inscritas == 0) | (2 * aprobadas < inscritas)


def marcar_pension_atrasada(alumnos: Alumnos) -> np.ndarray:
    """Marca a quien no tiene la pensión al día.

    Args:
        alumnos: los de la muestra.

    Returns:
        Un booleano por alumno.
    """
    return alumnos.columnas["pension_al_dia"] == 0


def calcular_nivel(alumnos: Alumnos) -> np.ndarray:
    """Cuenta las condiciones de la regla que cumple cada alumno.

    Args:
        alumnos: los de la muestra.

    Returns:
        2, 1 o 0 por alumno; la regla marca a los de 1 y 2.
    """
    return marcar_bajo_mitad(alumnos).astype(np.int64) + marcar_pension_atrasada(alumnos)


def puntuar(alumnos: Alumnos) -> np.ndarray:
    """Da el puntaje de la regla: el par (nivel, unidades aprobadas), sin el id (D21 y D26).

    Args:
        alumnos: los de la muestra.

    Returns:
        Mayor es más riesgo: primero el nivel y, dentro de él, menos unidades aprobadas.
    """
    aprobadas = alumnos.columnas["unidades_aprobadas_s1"]
    return calcular_nivel(alumnos) * PESO_NIVEL - aprobadas
