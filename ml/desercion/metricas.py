"""Calcula las métricas de la spec, con su redondeo, sus desempates y su capacidad.

Entradas  : el resultado de cada alumno y el puntaje o la probabilidad de un método.
Salidas   : K1, K2, K3 y K5 a 4 decimales, el orden de una lista y la capacidad.
"""

from collections.abc import Sequence

import numpy as np
from sklearn.metrics import average_precision_score, brier_score_loss

DECIMALES = 4
CAPACIDAD_PORCENTAJE = 15


def redondear(valor: float) -> float:
    """Redondea a los 4 decimales que publica la spec (D27).

    Args:
        valor: el número.

    Returns:
        El número redondeado con ``numpy.round``.
    """
    return float(np.round(valor, DECIMALES))


def tomar_techo(porcentaje: int, total: int) -> int:
    """Calcula «porcentaje % de total, hacia arriba» en enteros (D30).

    Args:
        porcentaje: de 0 a 100.
        total: la cantidad.

    Returns:
        El entero hacia arriba.
    """
    return (porcentaje * total + 99) // 100


def calcular_capacidad(total: int) -> int:
    """Calcula los alumnos que el tutor alcanza a llamar (D9).

    Args:
        total: alumnos de la muestra.

    Returns:
        El 15 % hacia arriba.
    """
    return tomar_techo(CAPACIDAD_PORCENTAJE, total)


def ordenar(puntaje: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """Ordena de mayor a menor puntaje y, en empate, por id.

    Args:
        puntaje: el riesgo que un método da a cada alumno.
        ids: el id de cada alumno.

    Returns:
        Las posiciones, en el orden de la lista.
    """
    # lexsort usa la última clave como principal.
    return np.lexsort((ids, -puntaje))


def marcar_capacidad(puntaje: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """Marca a los alumnos que quedan dentro de la capacidad.

    Args:
        puntaje: el riesgo que un método da a cada alumno.
        ids: el id de cada alumno.

    Returns:
        Un booleano por alumno, en el orden de entrada.
    """
    marcas = np.zeros(len(ids), dtype=bool)
    marcas[ordenar(puntaje, ids)[: calcular_capacidad(len(ids))]] = True
    return marcas


def medir(
    abandona: np.ndarray,
    puntaje: np.ndarray,
    ids: np.ndarray,
    probabilidad: np.ndarray | None = None,
) -> dict[str, float]:
    """Mide un método en una muestra.

    Args:
        abandona: 1 o 0 por alumno.
        puntaje: el riesgo, que ordena la lista.
        ids: el id de cada alumno.
        probabilidad: probabilidad redondeada; sin ella no hay K5 (D22).

    Returns:
        K1, K2, K3 y, con probabilidad, K5.
    """
    dentro = marcar_capacidad(puntaje, ids)
    hallados = int(abandona[dentro].sum())
    metricas = {
        # K1 toma los empates como un solo umbral: no depende del id (D21).
        "K1": redondear(average_precision_score(abandona, puntaje)),
        "K2": redondear(hallados / int(abandona.sum())),
        "K3": redondear(hallados / int(dentro.sum())),
    }
    if probabilidad is not None:
        metricas["K5"] = redondear(brier_score_loss(abandona, probabilidad))
    return metricas


def medir_azar(abandona: np.ndarray, prevalencia_entrenamiento: float) -> dict[str, float]:
    """Calcula el valor esperado de un sorteo (D23).

    Args:
        abandona: 1 o 0 por alumno de la muestra.
        prevalencia_entrenamiento: tasa de abandono de la parte de entrenamiento.

    Returns:
        K1 y K3 iguales a la prevalencia, K2 la capacidad sobre el tamaño y K5 el Brier de la
        probabilidad constante.
    """
    prevalencia = redondear(abandona.mean())
    constante = np.full(len(abandona), redondear(prevalencia_entrenamiento))
    return {
        "K1": prevalencia,
        "K2": redondear(calcular_capacidad(len(abandona)) / len(abandona)),
        "K3": prevalencia,
        "K5": redondear(brier_score_loss(abandona, constante)),
    }


def promediar(valores: Sequence[float]) -> float:
    """Calcula la media de validación con los valores ya redondeados (D27).

    Args:
        valores: un valor por pliegue.

    Returns:
        La media, redondeada.
    """
    return redondear(np.mean(valores))
