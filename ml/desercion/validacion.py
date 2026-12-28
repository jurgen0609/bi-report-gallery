"""Valida en 5 pliegues sobre el entrenamiento, elige el candidato y fija el método de la lista.

Entradas  : los alumnos de entrenamiento; la prueba no se recibe.
Salidas   : cada métrica por modelo en cada pliegue y su media, el candidato elegido y el método
            que publica la lista.
"""

from dataclasses import dataclass

from sklearn.model_selection import StratifiedKFold

from ml.desercion import ParadaModeloError
from ml.desercion.datos import Alumnos
from ml.desercion.metricas import medir, medir_azar, promediar, redondear
from ml.desercion.modelos import crear_boosting, crear_logistica, entrenar, predecir
from ml.desercion.regla import puntuar
from ml.desercion.variables import LISTA_BLANCA, LISTA_SENSIBILIDAD

PLIEGUES = 5
# D16: la logística gana a esta distancia o menos de PR-AUC del boosting.
MARGEN_LOGISTICA = 0.02
# Decisión 4: el modelo entra con esta ventaja o más de recall sobre la regla.
UMBRAL_ENTRADA = 0.05
AZAR = "azar"
REGLA = "regla"
LOGISTICA = "logística"
BOOSTING = "boosting"
SENSIBILIDAD = "sensibilidad"
LISTA_MODELO = "modelo"
LISTA_REGLA = "regla"

type Metricas = dict[str, dict[str, float]]


@dataclass(frozen=True)
class Validacion:
    """Resultado de la validación cruzada.

    Attributes:
        pliegues: por pliegue, las métricas de cada modelo.
        medias: la media de cada métrica por modelo.
        metodo_lista: ``modelo`` o ``regla``, fijado antes de abrir la prueba (D28).
    """

    pliegues: list[Metricas]
    medias: Metricas
    metodo_lista: str


def medir_pliegue(parte: Alumnos, validacion: Alumnos, semilla: int) -> Metricas:
    """Mide las líneas base, los candidatos y la sensibilidad en un pliegue.

    Args:
        parte: alumnos con los que se entrena.
        validacion: alumnos con los que se mide.
        semilla: semilla del boosting.

    Returns:
        Las métricas de cada modelo.
    """
    abandona, ids = validacion.abandona, validacion.ids
    metricas = {
        AZAR: medir_azar(abandona, parte.abandona.mean()),
        REGLA: medir(abandona, puntuar(validacion), ids),
    }
    candidatos = (
        (LOGISTICA, crear_logistica(), LISTA_BLANCA),
        (BOOSTING, crear_boosting(semilla), LISTA_BLANCA),
        (SENSIBILIDAD, crear_logistica(), LISTA_SENSIBILIDAD),
    )
    for nombre, estimador, variables in candidatos:
        tuberia = entrenar(estimador, variables, parte)
        probabilidad = predecir(tuberia, variables, validacion)
        metricas[nombre] = medir(abandona, probabilidad, ids, probabilidad)
    return metricas


def validar(entrenamiento: Alumnos, semilla: int) -> Validacion:
    """Corre la validación cruzada estratificada.

    Args:
        entrenamiento: alumnos de entrenamiento, ordenados por id.
        semilla: semilla de la spec (D17).

    Returns:
        Las métricas y el método de la lista.
    """
    divisor = StratifiedKFold(n_splits=PLIEGUES, shuffle=True, random_state=semilla)
    pliegues = [
        medir_pliegue(entrenamiento.tomar(parte), entrenamiento.tomar(resto), semilla)
        for parte, resto in divisor.split(entrenamiento.ids, entrenamiento.abandona)
    ]
    medias = {
        modelo: {
            metrica: promediar([pliegue[modelo][metrica] for pliegue in pliegues])
            for metrica in pliegues[0][modelo]
        }
        for modelo in pliegues[0]
    }
    return Validacion(pliegues, medias, fijar_metodo_lista(medias))


def fijar_metodo_lista(medias: Metricas) -> str:
    """Aplica el umbral de entrada con las medias publicadas (decisión 4 y D27).

    Args:
        medias: la media de cada métrica por modelo.

    Returns:
        ``modelo`` si supera a la regla por 0.05 o más de recall; si no, ``regla``.
    """
    ventaja = redondear(medias[LOGISTICA]["K2"] - medias[REGLA]["K2"])
    return LISTA_MODELO if ventaja >= UMBRAL_ENTRADA else LISTA_REGLA


def exigir_eleccion(medias: Metricas) -> None:
    """Exige que gane la logística antes de abrir la prueba (D16).

    Args:
        medias: la media de cada métrica por modelo.

    Raises:
        ParadaModeloError: si el boosting gana por más de 0.02 de PR-AUC.
    """
    diferencia = redondear(medias[BOOSTING]["K1"] - medias[LOGISTICA]["K1"])
    if diferencia > MARGEN_LOGISTICA:
        raise ParadaModeloError(
            f"El boosting gana por {diferencia:.4f} de PR-AUC (D16): la prueba no se abre"
        )
