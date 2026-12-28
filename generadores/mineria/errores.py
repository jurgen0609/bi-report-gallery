"""Elige dónde cae cada uno de los ocho errores del origen de la mina.

Entradas  : los equipos, las paradas, el turno de referencia y un flujo de azar propio.
Salidas   : las horas de equipo que llegan tarde o dañadas y las paradas que se corrigen o cuya
            apertura llega después del cierre (spec, sección 11).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from generadores.mineria import dimensiones as dim

HORAS_POR_TURNO = 12
LECTURAS_POR_HORA = 720
HORAS_TARDIAS = 12
HORAS_INVERTIDAS = 4
REPETIDA, RELOJ, CARGA_IMPOSIBLE, ILEGIBLE = "repetida", "reloj", "carga_imposible", "ilegible"
# Por tipo: cuántos bloques y cuántas lecturas seguidas tiene cada uno.
BLOQUES = {REPETIDA: (50, 36), RELOJ: (5, 120), CARGA_IMPOSIBLE: (8, 60), ILEGIBLE: (250, 1)}
CARGAS_IMPOSIBLES_T = (999, -40)
# Un camión fuera del catálogo envía media hora en dos turnos.
CAMION_DESCONOCIDO = "C-31"
LECTURAS_DESCONOCIDAS = 360
HORA_DESCONOCIDA = 5
TURNO_DESCONOCIDO = 9
PARADAS_CORREGIDAS = 24
APERTURAS_ATRASADAS = 12
# Un error de digitación confunde estas dos causas entre sí.
CAUSA_CONFUNDIDA = {
    dim.ID_CAUSA[dim.SIN_OPERADOR]: dim.ID_CAUSA[dim.FALLA],
    dim.ID_CAUSA[dim.FALLA]: dim.ID_CAUSA[dim.SIN_OPERADOR],
}

# Turno, código de equipo y hora del turno.
type HoraEquipo = tuple[int, str, int]


@dataclass(frozen=True)
class Bloque:
    """Lecturas seguidas de una hora que salen con un mismo error.

    Attributes:
        tipo: una clave de ``BLOQUES``.
        inicio: posición de la primera lectura dentro de la hora.
        largo: cantidad de lecturas.
        variante: número del bloque dentro de su tipo.
    """

    tipo: str
    inicio: int
    largo: int
    variante: int


@dataclass(frozen=True)
class PlanLecturas:
    """Errores de las lecturas de todo el período.

    Attributes:
        tardias: horas de equipo que llegan en el reenvío; verdadero si llegan invertidas.
        bloques: el bloque dañado de cada hora de equipo que tiene uno.
        turnos_desconocidos: turnos en los que envía el camión fuera del catálogo.
    """

    tardias: dict[HoraEquipo, bool]
    bloques: dict[HoraEquipo, Bloque]
    turnos_desconocidos: frozenset[int]


def sortear_libre(
    azar: np.random.Generator,
    turnos: Sequence[int],
    equipos: Sequence[str],
    usadas: set[HoraEquipo],
    con_tardia: set[tuple[int, str]],
) -> HoraEquipo:
    """Sortea una hora de equipo sin error y fuera de los turnos con una hora tardía.

    Args:
        azar: el flujo de los errores.
        turnos: turnos candidatos.
        equipos: equipos candidatos.
        usadas: horas que ya tienen un error; suma la elegida.
        con_tardia: pares de turno y equipo que ya tienen una hora tardía.

    Returns:
        La hora elegida.
    """
    while True:
        clave = (
            turnos[azar.integers(len(turnos))],
            equipos[azar.integers(len(equipos))],
            int(azar.integers(1, HORAS_POR_TURNO + 1)),
        )
        if clave not in usadas and clave[:2] not in con_tardia:
            usadas.add(clave)
            return clave


def sortear_lecturas(
    equipos: Mapping[str, str], referencia: int, azar: np.random.Generator
) -> PlanLecturas:
    """Reparte los errores de las lecturas, uno por hora de equipo como máximo.

    El turno de referencia recibe al menos un caso de cada error y el anterior, una hora tardía.

    Args:
        equipos: tipo de cada equipo por su código.
        referencia: el turno de referencia, que es el último.
        azar: el flujo de los errores.

    Returns:
        El plan.
    """
    todos_los_turnos = range(1, referencia + 1)
    codigos = list(equipos)
    camiones = [codigo for codigo, tipo in equipos.items() if tipo == dim.CAMION]
    usadas: set[HoraEquipo] = set()
    con_tardia: set[tuple[int, str]] = set()

    tardias = {}
    for numero in range(HORAS_TARDIAS):
        fijo = {0: [referencia - 1], 1: [referencia]}.get(numero, todos_los_turnos)
        clave = sortear_libre(azar, fijo, codigos, usadas, con_tardia)
        con_tardia.add(clave[:2])
        tardias[clave] = numero < HORAS_INVERTIDAS

    bloques = {}
    for tipo, (cantidad, largo) in BLOQUES.items():
        candidatos = camiones if tipo == CARGA_IMPOSIBLE else codigos
        for numero in range(cantidad):
            turnos = [referencia] if numero == 0 else todos_los_turnos
            if tipo == ILEGIBLE:
                turnos = [numero % referencia + 1]
            clave = sortear_libre(azar, turnos, candidatos, usadas, con_tardia)
            inicio = int(azar.integers(LECTURAS_POR_HORA - largo + 1))
            bloques[clave] = Bloque(tipo, inicio, largo, numero)
    return PlanLecturas(tardias, bloques, frozenset({TURNO_DESCONOCIDO, referencia}))


def sortear_paradas(
    paradas: Sequence[Mapping], referencia: int, azar: np.random.Generator
) -> tuple[set[int], set[int]]:
    """Elige las paradas con la causa mal digitada y las de apertura atrasada.

    Args:
        paradas: las paradas, con ``IdParada``, ``IdTurno`` e ``IdCausa``, en orden.
        referencia: el turno de referencia, que recibe al menos una de cada una.
        azar: el flujo de los errores.

    Returns:
        Los identificadores de las corregidas y los de las atrasadas, sin ninguno en común.
    """

    def elegir(candidatas: list[int], cantidad: int) -> list[int]:
        return azar.choice(candidatas, size=cantidad, replace=False).tolist()

    corregibles = [p for p in paradas if p["IdCausa"] in CAUSA_CONFUNDIDA]
    propia = next(p["IdParada"] for p in corregibles if p["IdTurno"] == referencia)
    resto = [p["IdParada"] for p in corregibles if p["IdParada"] != propia]
    corregidas = {propia, *elegir(resto, PARADAS_CORREGIDAS - 1)}

    libres = [p for p in paradas if p["IdParada"] not in corregidas]
    propia = next(p["IdParada"] for p in libres if p["IdTurno"] == referencia)
    resto = [p["IdParada"] for p in libres if p["IdTurno"] != referencia]
    atrasadas = {propia, *elegir(resto, APERTURAS_ATRASADAS - 1)}
    return corregidas, atrasadas
