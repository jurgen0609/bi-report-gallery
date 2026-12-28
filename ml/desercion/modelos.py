"""Arma la preparación y los dos candidatos, los entrena y predice (decisión 3 y D15).

Entradas  : los alumnos de entrenamiento y las variables de la lista blanca.
Salidas   : un ``Pipeline`` entrenado y la probabilidad de abandono a 4 decimales.
"""

import warnings
from collections.abc import Sequence

import numpy as np
from sklearn.base import BaseEstimator
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.desercion import ParadaModeloError
from ml.desercion.datos import Alumnos
from ml.desercion.metricas import DECIMALES
from ml.desercion.variables import NOMINALES

# Una categoría con menos alumnos que esto va junta en «otra» (sección 8 de la spec).
MINIMO_CATEGORIA = 20
C_LOGISTICA = 1.0
ITERACIONES_LOGISTICA = 1000


def armar_preparacion(variables: Sequence[str]) -> ColumnTransformer:
    """Arma la preparación: one-hot en las nominales y estandarizado en el resto.

    Args:
        variables: columnas de la matriz, en orden.

    Returns:
        Un transformador por variable, para que la salida respete el orden de la lista (D25).
    """
    pasos = []
    for posicion, variable in enumerate(variables):
        if variable in NOMINALES:
            paso = OneHotEncoder(
                min_frequency=MINIMO_CATEGORIA, handle_unknown="ignore", sparse_output=False
            )
        else:
            paso = StandardScaler()
        pasos.append((variable, paso, [posicion]))
    return ColumnTransformer(pasos)


def crear_logistica() -> LogisticRegression:
    """Crea la regresión logística con la regularización L2 de fábrica.

    Returns:
        El estimador sin entrenar.
    """
    return LogisticRegression(C=C_LOGISTICA, max_iter=ITERACIONES_LOGISTICA)


def crear_boosting(semilla: int) -> HistGradientBoostingClassifier:
    """Crea el gradient boosting de fábrica.

    Args:
        semilla: semilla de la spec (D17).

    Returns:
        El estimador sin entrenar.
    """
    return HistGradientBoostingClassifier(random_state=semilla)


def entrenar(estimador: BaseEstimator, variables: Sequence[str], alumnos: Alumnos) -> Pipeline:
    """Entrena la preparación y el estimador con los mismos alumnos.

    Args:
        estimador: el candidato.
        variables: columnas de la lista blanca.
        alumnos: los de entrenamiento, ordenados por id.

    Returns:
        El ``Pipeline`` entrenado.

    Raises:
        ParadaModeloError: si el estimador avisa que no convergió (D32).
    """
    tuberia = Pipeline([("preparacion", armar_preparacion(variables)), ("estimador", estimador)])
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        try:
            tuberia.fit(alumnos.armar_matriz(variables), alumnos.abandona)
        except ConvergenceWarning as aviso:
            raise ParadaModeloError(f"El modelo no converge (D32): {aviso}") from aviso
    return tuberia


def predecir(tuberia: Pipeline, variables: Sequence[str], alumnos: Alumnos) -> np.ndarray:
    """Predice la probabilidad de abandono, redondeada antes de ordenar y de la huella (D6).

    Args:
        tuberia: el modelo entrenado.
        variables: las mismas columnas del entrenamiento.
        alumnos: a quienes se predice.

    Returns:
        Una probabilidad por alumno, a 4 decimales.
    """
    probabilidad = tuberia.predict_proba(alumnos.armar_matriz(variables))[:, 1]
    return np.round(probabilidad, DECIMALES)
