"""Define las plazas por cubrir: cuánto tardan en cubrirse y cuándo se amplía el hospital.

Entradas  : los parámetros y los flujos de azar de la plaza.
Salidas   : las plazas de ampliación por mes y los días de cobertura de cada plaza.
"""

from dataclasses import dataclass
from datetime import date

import numpy as np

from generadores.comun.azar import repartir_entero
from generadores.salud.parametros import Parametros


@dataclass
class Plaza:
    """Puesto por cubrir.

    Attributes:
        servicio: clave del servicio.
        grupo: clave del grupo.
        apertura: día en que se abre.
        cobertura: día en que ingresa quien la cubre; vacío si sigue abierta en el corte.
    """

    servicio: int
    grupo: int
    apertura: date
    cobertura: date | None = None


def listar_celdas(parametros: Parametros) -> list[tuple[int, int]]:
    """Lista las combinaciones de servicio y grupo.

    Args:
        parametros: los parámetros.

    Returns:
        Pares de claves, por servicio y grupo.
    """
    servicios = range(1, len(parametros["servicio"]) + 1)
    grupos = range(1, len(parametros["grupo"]) + 1)
    return [(servicio, grupo) for servicio in servicios for grupo in grupos]


def pesar_celdas(parametros: Parametros) -> list[int]:
    """Devuelve la dotación prevista de cada celda, en el orden de ``listar_celdas``.

    Args:
        parametros: los parámetros.

    Returns:
        Un peso por celda.
    """
    claves = ("enfermeras", "tecnicos")
    return [servicio[clave] for servicio in parametros["servicio"] for clave in claves]


def sortear_dias(azar: np.random.Generator, parametros: Parametros, apertura: date) -> int:
    """Sortea los días entre la apertura y la cobertura de una plaza.

    Args:
        azar: flujo de la cobertura.
        parametros: los parámetros.
        apertura: día en que se abre; decide qué rango aplica.

    Returns:
        Los días calendario.
    """
    etapa = "dias_alza" if apertura >= parametros["sector"]["inicio_alza"] else "dias_base"
    minimo, maximo = parametros["cobertura"][etapa]
    return int(azar.integers(minimo, maximo + 1))


def programar_ampliaciones(
    azar: np.random.Generator, parametros: Parametros, cierres: list[date]
) -> dict[date, list[Plaza]]:
    """Reparte las plazas nuevas del hospital entre celdas y meses.

    El total por celda es fijo; el azar decide el orden y el día.

    Args:
        azar: flujo de la ampliación.
        parametros: los parámetros.
        cierres: fines de mes de la historia.

    Returns:
        Las plazas que se abren en cada mes, por fin de mes.
    """
    celdas = listar_celdas(parametros)
    cantidades = repartir_entero(parametros["hospital"]["ampliaciones"], pesar_celdas(parametros))
    plazas = [
        celda for celda, cantidad in zip(celdas, cantidades, strict=True) for _ in range(cantidad)
    ]
    orden = azar.permutation(len(plazas))
    por_mes: dict[date, list[Plaza]] = {cierre: [] for cierre in cierres}
    for posicion, indice in enumerate(orden):
        cierre = cierres[posicion * len(cierres) // len(plazas)]
        dia = int(azar.integers(1, cierre.day + 1))
        servicio, grupo = plazas[indice]
        por_mes[cierre].append(Plaza(servicio, grupo, cierre.replace(day=dia)))
    return por_mes
