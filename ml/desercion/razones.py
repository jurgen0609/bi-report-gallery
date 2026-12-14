"""Calcula las razones de cada alumno y el peso de cada variable del modelo (D10, D27, D35, D36).

Entradas  : el ``Pipeline`` entrenado, los alumnos de entrenamiento y los de la prueba.
Salidas   : la tabla ``razon``, una fila por alumno y razón, y los pesos por variable.
"""

from collections.abc import Mapping, Sequence

import numpy as np
import pyarrow as pa
from sklearn.pipeline import Pipeline

from ml.desercion.catalogo import describir, es_atendible
from ml.desercion.datos import Alumnos
from ml.desercion.metricas import DECIMALES
from ml.desercion.regla import marcar_bajo_mitad, marcar_pension_atrasada
from ml.desercion.tablas import armar_decimales

RAZONES_POR_ALUMNO = 3

type Razon = tuple[str, float | None]


def sumar_aportes(
    tuberia: Pipeline, variables: Sequence[str], entrenamiento: Alumnos, alumnos: Alumnos
) -> np.ndarray:
    """Suma el aporte de cada variable, sin redondear: coeficiente por desvío de la media.

    Args:
        tuberia: el modelo lineal entrenado.
        variables: columnas del modelo, en orden.
        entrenamiento: de donde sale la media en la escala preparada.
        alumnos: a quienes se explica.

    Returns:
        Una fila por alumno y una columna por variable, sumadas sus columnas one-hot.
    """
    preparacion, estimador = tuberia["preparacion"], tuberia["estimador"]
    media = preparacion.transform(entrenamiento.armar_matriz(variables)).mean(axis=0)
    desvios = preparacion.transform(alumnos.armar_matriz(variables)) - media
    columnas = desvios * estimador.coef_[0]
    aportes = [columnas[:, preparacion.output_indices_[v]].sum(axis=1) for v in variables]
    return np.column_stack(aportes)


def calcular_aportes(
    tuberia: Pipeline, variables: Sequence[str], entrenamiento: Alumnos, alumnos: Alumnos
) -> np.ndarray:
    """Calcula el aporte de cada variable a 4 decimales; el redondeo va después de sumar (D27).

    Args:
        tuberia: el modelo lineal entrenado.
        variables: columnas del modelo, en orden.
        entrenamiento: de donde sale la media en la escala preparada.
        alumnos: a quienes se explica.

    Returns:
        Una fila por alumno y una columna por variable.
    """
    return np.round(sumar_aportes(tuberia, variables, entrenamiento, alumnos), DECIMALES)


def calcular_pesos(
    tuberia: Pipeline, variables: Sequence[str], entrenamiento: Alumnos
) -> dict[str, float]:
    """Calcula el peso de cada variable: desviación estándar de su aporte al entrenar (D35).

    En una variable estandarizada da el valor absoluto de su coeficiente. En una nominal mide
    cuánto mueve el puntaje entre alumnos, y no crece con el número de categorías.

    Args:
        tuberia: el modelo lineal entrenado.
        variables: columnas del modelo, en orden.
        entrenamiento: los alumnos con que se entrenó.

    Returns:
        El peso por variable, redondeado.
    """
    dispersion = sumar_aportes(tuberia, variables, entrenamiento, entrenamiento).std(axis=0)
    return {
        variable: float(np.round(valor, DECIMALES))
        for variable, valor in zip(variables, dispersion, strict=True)
    }


def elegir_razones(aportes: Sequence[float], variables: Sequence[str]) -> list[Razon]:
    """Elige las 3 mayores razones positivas de un alumno.

    Args:
        aportes: el aporte redondeado de cada variable.
        variables: los nombres, en el mismo orden.

    Returns:
        Variable y aporte, de mayor a menor; en empate, por nombre.
    """
    positivas = [
        (variable, float(aporte))
        for variable, aporte in zip(variables, aportes, strict=True)
        if aporte > 0
    ]
    return sorted(positivas, key=lambda razon: (-razon[1], razon[0]))[:RAZONES_POR_ALUMNO]


def listar_razones_regla(alumnos: Alumnos) -> list[list[Razon]]:
    """Da las condiciones de la regla que cumple cada alumno, sin aporte (D28).

    Args:
        alumnos: los de la prueba.

    Returns:
        Por alumno, 0 a 2 razones, en el orden en que la spec nombra las condiciones.
    """
    condiciones = zip(marcar_bajo_mitad(alumnos), marcar_pension_atrasada(alumnos), strict=True)
    return [
        [("unidades_aprobadas_s1", None)] * int(bajo) + [("pension_al_dia", None)] * int(atraso)
        for bajo, atraso in condiciones
    ]


def armar_razon(
    alumnos: Alumnos, razones: Sequence[Sequence[Razon]], carreras: Mapping[int, str]
) -> pa.Table:
    """Arma la tabla de razones con el texto de cada una.

    Args:
        alumnos: los de la prueba.
        razones: por alumno, sus razones en orden.
        carreras: nombre de cada carrera.

    Returns:
        Una fila por alumno y razón.
    """
    nombres = list(alumnos.columnas)
    filas = []
    for posicion, de_alumno in enumerate(razones):
        valores = {nombre: alumnos.columnas[nombre][posicion].item() for nombre in nombres}
        filas.extend(
            (valores["id_alumno"], orden, variable, aporte, describir(variable, valores, carreras))
            for orden, (variable, aporte) in enumerate(de_alumno, start=1)
        )
    ids, ordenes, variables, aportes, textos = zip(*filas, strict=True)
    return pa.table(
        {
            "IdAlumno": pa.array(ids, pa.string()),
            "Orden": pa.array(ordenes, pa.int32()),
            "Variable": pa.array(variables, pa.string()),
            "Aporte": armar_decimales(aportes),
            "Texto": pa.array(textos, pa.string()),
            "Atendible": pa.array([es_atendible(v) for v in variables], pa.bool_()),
        }
    )
