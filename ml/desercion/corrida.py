"""Hace la corrida sobre la prueba: reentrena, predice una vez y arma las salidas.

Entradas  : entrenamiento, prueba, la validación y el nombre de cada carrera.
Salidas   : las 8 tablas del modelo, las cifras de control del manifiesto y sus secciones propias.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

import sklearn

from generadores.comun.salida import Tabla
from ml.desercion.datos import Alumnos, calcular_huella_ids
from ml.desercion.metricas import calcular_capacidad, marcar_capacidad, medir, medir_azar
from ml.desercion.modelos import crear_logistica, entrenar, predecir
from ml.desercion.razones import (
    armar_razon,
    calcular_aportes,
    calcular_pesos,
    elegir_razones,
    listar_razones_regla,
)
from ml.desercion.regla import puntuar
from ml.desercion.tablas import (
    armar_calibracion,
    armar_captura,
    armar_grupo,
    armar_metrica,
    armar_peso,
    armar_prediccion,
    armar_variable,
    listar_metricas,
)
from ml.desercion.validacion import (
    AZAR,
    LISTA_MODELO,
    LOGISTICA,
    REGLA,
    SENSIBILIDAD,
    Validacion,
)
from ml.desercion.variables import LISTA_BLANCA, LISTA_SENSIBILIDAD

SIN_TILDES = str.maketrans("áéíóú ", "aeiou_")
PESO_COMPLETO = "completo"


@dataclass(frozen=True)
class Corrida:
    """Lo que la corrida de prueba entrega.

    Attributes:
        tablas: las tablas a escribir.
        totales: cifras de control por código.
        extras: secciones propias del manifiesto.
    """

    tablas: list[Tabla]
    totales: dict[str, int | Decimal]
    extras: dict[str, object]


def calcular_totales(
    entrenamiento: Alumnos, prueba: Alumnos, validacion: Validacion, metricas: Mapping
) -> dict[str, int | Decimal]:
    """Arma las cifras de control del modelo (C5, C6, C7, C15 y C16).

    Args:
        entrenamiento: la parte de entrenamiento.
        prueba: la parte de prueba.
        validacion: pliegues y medias.
        metricas: las de prueba por modelo.

    Returns:
        Cada cifra por su código.
    """
    totales: dict[str, int | Decimal] = {
        "c05_entrenamiento": len(entrenamiento),
        "c05_entrenamiento_abandonos": int(entrenamiento.abandona.sum()),
        "c05_prueba": len(prueba),
        "c05_prueba_abandonos": int(prueba.abandona.sum()),
        "c06_capacidad": calcular_capacidad(len(prueba)),
        "c07_variables": len(LISTA_BLANCA),
        "c07_variables_sensibilidad": len(LISTA_SENSIBILIDAD),
        "c16_recall_azar": Decimal(f"{metricas[AZAR]['K2']:.4f}"),
    }
    for modelo, metrica, muestra, valor in listar_metricas(validacion, metricas):
        codigo = f"c15_{modelo}_{metrica}_{muestra}".lower().translate(SIN_TILDES)
        totales[codigo] = Decimal(f"{valor:.4f}")
    return totales


def correr_prueba(
    entrenamiento: Alumnos,
    prueba: Alumnos,
    validacion: Validacion,
    carreras: Mapping[int, str],
) -> Corrida:
    """Reentrena el elegido y el de sensibilidad y mide la prueba.

    Args:
        entrenamiento: alumnos de entrenamiento.
        prueba: alumnos de la prueba.
        validacion: fija el método de la lista.
        carreras: nombre de cada carrera.

    Returns:
        Las tablas, las cifras y las secciones del manifiesto.
    """
    modelo = entrenar(crear_logistica(), LISTA_BLANCA, entrenamiento)
    sensibilidad = entrenar(crear_logistica(), LISTA_SENSIBILIDAD, entrenamiento)
    probabilidad = predecir(modelo, LISTA_BLANCA, prueba)
    probabilidad_sensibilidad = predecir(sensibilidad, LISTA_SENSIBILIDAD, prueba)
    abandona, ids = prueba.abandona, prueba.ids
    # El boosting no se mide en la prueba (D24).
    metricas = {
        AZAR: medir_azar(abandona, entrenamiento.abandona.mean()),
        REGLA: medir(abandona, puntuar(prueba), ids),
        LOGISTICA: medir(abandona, probabilidad, ids, probabilidad),
        SENSIBILIDAD: medir(abandona, probabilidad_sensibilidad, ids, probabilidad_sensibilidad),
    }
    totales = calcular_totales(entrenamiento, prueba, validacion, metricas)
    es_modelo = validacion.metodo_lista == LISTA_MODELO
    if es_modelo:
        aportes = calcular_aportes(modelo, LISTA_BLANCA, entrenamiento, prueba)
        razones = [elegir_razones(fila, LISTA_BLANCA) for fila in aportes]
        dentro = marcar_capacidad(probabilidad, ids)
        # K4: las probabilidades ya tienen 4 decimales, así que la suma es exacta.
        totales["c13_abandono_esperado"] = sum(
            Decimal(f"{valor:.4f}") for valor in probabilidad[dentro]
        )
    else:
        razones = listar_razones_regla(prueba)
        dentro = marcar_capacidad(puntuar(prueba), ids)
    pesos = {
        PESO_COMPLETO: calcular_pesos(modelo, LISTA_BLANCA, entrenamiento),
        SENSIBILIDAD: calcular_pesos(sensibilidad, LISTA_SENSIBILIDAD, entrenamiento),
    }
    tablas = [
        Tabla(
            "prediccion",
            armar_prediccion(prueba, probabilidad, validacion.metodo_lista),
            ["IdAlumno"],
        ),
        Tabla("razon", armar_razon(prueba, razones, carreras), ["IdAlumno", "Orden"]),
        Tabla("captura", armar_captura(prueba, probabilidad), ["Percentil", "Metodo"]),
        Tabla("calibracion", armar_calibracion(prueba, probabilidad), ["Decil"]),
        Tabla("grupo", armar_grupo(prueba, probabilidad, dentro), ["Rasgo", "Grupo"]),
        Tabla("metrica", armar_metrica(validacion, metricas), ["Modelo", "Metrica", "Muestra"]),
        Tabla("peso", armar_peso(pesos), ["Modelo", "Variable"]),
        Tabla("variable", armar_variable(), ["Variable"]),
    ]
    extras = {
        "particion": {"sha256_ids_prueba": calcular_huella_ids(prueba)},
        "modelo": {
            "elegido": LOGISTICA,
            "metodo_lista": validacion.metodo_lista,
            "scikit_learn": sklearn.__version__,
        },
    }
    return Corrida(tablas, totales, extras)
