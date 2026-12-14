"""Arma las tablas que el modelo entrega, con el grano de la sección 9 de la spec.

Entradas  : los alumnos de prueba, sus probabilidades y las métricas de validación y de prueba.
Salidas   : las tablas ``prediccion``, ``captura``, ``calibracion``, ``grupo``, ``metrica``,
            ``peso`` y ``variable``, con sus decimales a 4 posiciones.
"""

from collections.abc import Iterable, Mapping
from decimal import Decimal

import numpy as np
import pyarrow as pa
from sklearn.metrics import brier_score_loss

from generadores.educacion.cifras import (
    CODIGO_PORTUGUESA,
    CODIGO_SOLTERO,
    EDAD_TRAMO_MEDIO,
    EDAD_TRAMO_MENOR,
)
from ml.desercion.catalogo import VARIABLES, es_atendible
from ml.desercion.datos import Alumnos
from ml.desercion.metricas import marcar_capacidad, ordenar, redondear, tomar_techo
from ml.desercion.regla import calcular_nivel, puntuar
from ml.desercion.validacion import AZAR, LISTA_MODELO, LISTA_REGLA, Validacion

DECILES = 10
PERCENTILES = 100
# D11: con menos alumnos en la prueba, el grupo no permite concluir.
MINIMO_GRUPO = 30
TIPO_DECIMAL = pa.decimal128(9, 4)


def armar_decimales(valores: Iterable[float | None]) -> pa.Array:
    """Convierte números ya redondeados en una columna decimal de 4 posiciones.

    Args:
        valores: los números; ``None`` queda vacío.

    Returns:
        La columna.
    """
    return pa.array(
        [None if valor is None else Decimal(f"{valor:.4f}") for valor in valores], TIPO_DECIMAL
    )


def numerar_puestos(puntaje: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """Da el puesto de cada alumno en la lista de un método.

    Args:
        puntaje: el riesgo que el método da a cada alumno.
        ids: el id de cada alumno.

    Returns:
        El puesto desde 1, en el orden de entrada.
    """
    puestos = np.zeros(len(ids), dtype=np.int32)
    puestos[ordenar(puntaje, ids)] = np.arange(1, len(ids) + 1)
    return puestos


def armar_prediccion(prueba: Alumnos, probabilidad: np.ndarray, metodo_lista: str) -> pa.Table:
    """Arma la tabla de predicciones: una fila por alumno de la prueba.

    Args:
        prueba: los alumnos.
        probabilidad: la del modelo elegido, redondeada.
        metodo_lista: ``modelo`` o ``regla``.

    Returns:
        La tabla.
    """
    ids = prueba.ids
    puntaje_regla = puntuar(prueba)
    return pa.table(
        {
            "IdAlumno": pa.array(ids.tolist()),
            "Probabilidad": armar_decimales(probabilidad),
            "Puesto": pa.array(numerar_puestos(probabilidad, ids), pa.int32()),
            "EnCapacidad": pa.array(marcar_capacidad(probabilidad, ids)),
            "MarcaRegla": pa.array(calcular_nivel(prueba) > 0),
            "PuestoRegla": pa.array(numerar_puestos(puntaje_regla, ids), pa.int32()),
            "EnCapacidadRegla": pa.array(marcar_capacidad(puntaje_regla, ids)),
            "Abandona": pa.array(prueba.abandona, pa.int32()),
            "MetodoLista": pa.array([metodo_lista] * len(prueba)),
        }
    )


def armar_captura(prueba: Alumnos, probabilidad: np.ndarray) -> pa.Table:
    """Arma la captura: abandonos hallados según el porcentaje de alumnos contactados.

    Args:
        prueba: los alumnos.
        probabilidad: la del modelo elegido, redondeada.

    Returns:
        100 percentiles por cada método: modelo, regla y azar.
    """
    abandona, ids = prueba.abandona, prueba.ids
    alumnos, abandonos = len(prueba), int(abandona.sum())
    ordenes = {
        LISTA_MODELO: ordenar(probabilidad, ids),
        LISTA_REGLA: ordenar(puntuar(prueba), ids),
    }
    filas = []
    for percentil in range(1, PERCENTILES + 1):
        contactados = tomar_techo(percentil, alumnos)
        for metodo, orden in ordenes.items():
            hallados = int(abandona[orden[:contactados]].sum())
            filas.append((percentil, metodo, contactados, hallados, hallados / abandonos))
        # El azar es la esperanza del sorteo: su recall es la fracción contactada (D23).
        hallados_azar = contactados * abandonos / alumnos
        filas.append((percentil, AZAR, contactados, hallados_azar, contactados / alumnos))
    percentiles, metodos, contactados_, hallados_, recalls = zip(*filas, strict=True)
    return pa.table(
        {
            "Percentil": pa.array(percentiles, pa.int32()),
            "Metodo": pa.array(metodos),
            "Contactados": pa.array(contactados_, pa.int32()),
            "Hallados": armar_decimales(redondear(valor) for valor in hallados_),
            "Recall": armar_decimales(redondear(valor) for valor in recalls),
        }
    )


def armar_calibracion(prueba: Alumnos, probabilidad: np.ndarray) -> pa.Table:
    """Arma la calibración por decil de probabilidad, con los grupos por posición (D29).

    Args:
        prueba: los alumnos.
        probabilidad: la del modelo elegido, redondeada.

    Returns:
        10 deciles; el 1 es el de menor probabilidad.
    """
    abandona = prueba.abandona
    # De menor a mayor probabilidad y, en empate, por id.
    orden = np.lexsort((prueba.ids, probabilidad))
    deciles = np.array_split(orden, DECILES)
    return pa.table(
        {
            "Decil": pa.array(range(1, DECILES + 1), pa.int32()),
            "Alumnos": pa.array([len(decil) for decil in deciles], pa.int32()),
            "ProbabilidadMedia": armar_decimales(
                redondear(probabilidad[decil].mean()) for decil in deciles
            ),
            "TasaReal": armar_decimales(redondear(abandona[decil].mean()) for decil in deciles),
        }
    )


def clasificar_grupos(alumnos: Alumnos) -> dict[str, np.ndarray]:
    """Da el grupo de cada alumno en cada rasgo (D11).

    Args:
        alumnos: los de la muestra.

    Returns:
        Por rasgo, el nombre del grupo de cada alumno.
    """
    columnas = alumnos.columnas
    edad = columnas["edad_ingreso"]
    tramos = np.where(
        edad <= EDAD_TRAMO_MENOR,
        "19 o menos",
        np.where(edad <= EDAD_TRAMO_MEDIO, "20 a 24", "25 o más"),
    )
    return {
        "Género": np.where(columnas["genero"] == 0, "mujer", "hombre"),
        "Nacionalidad": np.where(
            columnas["nacionalidad"] == CODIGO_PORTUGUESA, "portuguesa", "otra"
        ),
        "Internacional": np.where(columnas["internacional"] == 1, "sí", "no"),
        "Estado civil": np.where(columnas["estado_civil"] == CODIGO_SOLTERO, "soltero", "otro"),
        "Edad al ingresar": tramos,
        "Beca": np.where(columnas["becario"] == 1, "sí", "no"),
    }


def armar_grupo(prueba: Alumnos, probabilidad: np.ndarray, dentro: np.ndarray) -> pa.Table:
    """Arma el desempeño por grupo.

    Args:
        prueba: los alumnos.
        probabilidad: la del modelo elegido, redondeada: de ella sale el Brier (D28).
        dentro: quién queda en la capacidad con el método de la lista.

    Returns:
        Una fila por rasgo y grupo.
    """
    abandona = prueba.abandona
    filas = []
    for rasgo, grupos in clasificar_grupos(prueba).items():
        for grupo in sorted(set(grupos.tolist())):
            miembros = grupos == grupo
            abandonos = int(abandona[miembros].sum())
            hallados = int(abandona[miembros & dentro].sum())
            filas.append(
                {
                    "Rasgo": rasgo,
                    "Grupo": grupo,
                    "Alumnos": int(miembros.sum()),
                    "Abandonos": abandonos,
                    "EnCapacidad": int((miembros & dentro).sum()),
                    # Sin abandonos el recall no existe (D31).
                    "Recall": redondear(hallados / abandonos) if abandonos else None,
                    "Brier": redondear(
                        brier_score_loss(abandona[miembros], probabilidad[miembros])
                    ),
                    "GrupoChico": bool(miembros.sum() < MINIMO_GRUPO),
                }
            )
    esquema = pa.schema(
        [
            ("Rasgo", pa.string()),
            ("Grupo", pa.string()),
            ("Alumnos", pa.int32()),
            ("Abandonos", pa.int32()),
            ("EnCapacidad", pa.int32()),
            ("Recall", TIPO_DECIMAL),
            ("Brier", TIPO_DECIMAL),
            ("GrupoChico", pa.bool_()),
        ]
    )
    for fila in filas:
        for columna in ("Recall", "Brier"):
            if fila[columna] is not None:
                fila[columna] = Decimal(f"{fila[columna]:.4f}")
    return pa.Table.from_pylist(filas, schema=esquema)


def listar_metricas(validacion: Validacion, prueba: Mapping) -> list[tuple[str, str, str, float]]:
    """Lista cada métrica con su modelo y su muestra.

    Args:
        validacion: pliegues y medias.
        prueba: métricas de prueba por modelo; el boosting no está (D24).

    Returns:
        Tuplas de modelo, métrica, muestra y valor.
    """
    muestras = [
        (f"pliegue {numero}", pliegue) for numero, pliegue in enumerate(validacion.pliegues, 1)
    ]
    muestras += [("media de validación", validacion.medias), ("prueba", prueba)]
    return [
        (modelo, metrica, muestra, valor)
        for muestra, modelos in muestras
        for modelo, metricas in modelos.items()
        for metrica, valor in metricas.items()
    ]


def armar_metrica(validacion: Validacion, prueba: Mapping) -> pa.Table:
    """Arma la tabla de métricas (C15).

    Args:
        validacion: pliegues y medias.
        prueba: métricas de prueba por modelo.

    Returns:
        Una fila por modelo, métrica y muestra.
    """
    modelos, metricas, muestras, valores = zip(*listar_metricas(validacion, prueba), strict=True)
    return pa.table(
        {
            "Modelo": pa.array(modelos),
            "Metrica": pa.array(metricas),
            "Muestra": pa.array(muestras),
            "Valor": armar_decimales(valores),
        }
    )


def armar_peso(pesos: Mapping[str, Mapping[str, float]]) -> pa.Table:
    """Arma los pesos de cada variable en cada modelo.

    Args:
        pesos: por modelo, el peso de cada variable.

    Returns:
        Una fila por modelo y variable.
    """
    filas = [
        (modelo, variable, peso)
        for modelo, variables in pesos.items()
        for variable, peso in variables.items()
    ]
    modelos, variables, valores = zip(*filas, strict=True)
    return pa.table(
        {
            "Modelo": pa.array(modelos),
            "Variable": pa.array(variables),
            "Peso": armar_decimales(valores),
        }
    )


def armar_variable() -> pa.Table:
    """Arma la dimensión de variables desde el catálogo (D38).

    Returns:
        Una fila por variable de la lista blanca.
    """
    fichas = VARIABLES.values()
    return pa.table(
        {
            "Variable": pa.array(list(VARIABLES), pa.string()),
            "Etiqueta": pa.array([ficha.etiqueta for ficha in fichas], pa.string()),
            "Frase": pa.array([ficha.frase for ficha in fichas], pa.string()),
            "Atendible": pa.array([es_atendible(v) for v in VARIABLES], pa.bool_()),
            "Familia": pa.array([ficha.familia for ficha in fichas], pa.string()),
        }
    )
