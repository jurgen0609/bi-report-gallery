"""Lee los parámetros de la simulación y los convierte a la unidad de tiempo del generador.

Entradas  : ``generadores/mineria/parametros.toml``.
Salidas   : el documento y las conversiones a décimas de minuto enteras, contadas desde el inicio
            del turno: con enteros, dos corridas dan los mismos bytes.
"""

import tomllib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

RUTA_PARAMETROS = Path(__file__).resolve().parent / "parametros.toml"
DECIMAS_POR_MINUTO = 10
MINUTOS_POR_HORA = 60
MINUTOS_POR_DIA = 24 * MINUTOS_POR_HORA
DECIMAS_POR_HORA = MINUTOS_POR_HORA * DECIMAS_POR_MINUTO
SEGUNDOS_POR_DECIMA = 6

type Parametros = Mapping[str, Any]


def cargar_parametros(ruta: Path = RUTA_PARAMETROS) -> Parametros:
    """Lee el archivo de parámetros.

    Args:
        ruta: el TOML.

    Returns:
        El documento.
    """
    with ruta.open("rb") as archivo:
        return tomllib.load(archivo)


def a_decimas(minutos: float) -> int:
    """Convierte minutos a décimas de minuto.

    Args:
        minutos: duración o posición en minutos.

    Returns:
        Las décimas, enteras.
    """
    return round(minutos * DECIMAS_POR_MINUTO)


def leer_minuto_reloj(hora: str) -> int:
    """Convierte una hora de reloj en minutos desde la medianoche.

    Args:
        hora: ``HH:MM``.

    Returns:
        Los minutos.
    """
    horas, minutos = hora.split(":")
    return int(horas) * MINUTOS_POR_HORA + int(minutos)


def ubicar_en_turno(hora: str, inicio: str) -> int:
    """Ubica una hora de reloj dentro de un turno, aunque el turno cruce la medianoche.

    Args:
        hora: ``HH:MM`` del evento.
        inicio: ``HH:MM`` en que empieza el turno.

    Returns:
        Las décimas de minuto desde el inicio del turno.
    """
    return a_decimas((leer_minuto_reloj(hora) - leer_minuto_reloj(inicio)) % MINUTOS_POR_DIA)


def sortear_duracion(azar: np.random.Generator, rango: Sequence[float], factor: int = 1) -> int:
    """Sortea una duración uniforme, con las dos puntas incluidas.

    Args:
        azar: el flujo.
        rango: mínimo y máximo, en la unidad que ``factor`` convierte a minutos.
        factor: minutos por unidad; 60 para un rango en horas.

    Returns:
        La duración en décimas de minuto.
    """
    minimo, maximo = (a_decimas(valor * factor) for valor in rango)
    return int(azar.integers(minimo, maximo + 1))
