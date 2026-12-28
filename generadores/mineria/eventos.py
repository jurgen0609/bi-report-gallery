"""Programa las ventanas de tiempo que detienen a cada equipo en cada turno.

Entradas  : los parámetros, los turnos y la semilla.
Salidas   : por turno, las ventanas de cada equipo: sorteadas en los turnos sin guion y las del
            guion en el turno de referencia.
"""

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from generadores.comun.azar import crear_azar
from generadores.mineria import dimensiones as dim
from generadores.mineria.parametros import (
    DECIMAS_POR_HORA,
    MINUTOS_POR_HORA,
    Parametros,
    a_decimas,
    sortear_duracion,
    ubicar_en_turno,
)

# Si dos causas caen en el mismo minuto, queda la de número menor (spec, sección 7). Cambio y
# limpieza de frente ceden ante toda parada: son el trabajo de la pala en ese momento.
PRECEDENCIA = {
    dim.MANTENIMIENTO: 1,
    dim.FALLA: 1,
    dim.SIN_OPERADOR: 2,
    dim.TORMENTA: 3,
    dim.VOLADURA: 4,
    dim.SIN_CAUSA: 5,
    dim.REFRIGERIO: 6,
    dim.INSPECCION: 7,
    dim.CAMBIO_FRENTE: 8,
    dim.LIMPIEZA_FRENTE: 8,
}


@dataclass(frozen=True)
class Ventana:
    """Un intervalo en que una causa detiene a un equipo.

    Attributes:
        inicio: décimas de minuto desde el inicio del turno.
        fin: primera décima fuera de la ventana.
        causa: una de las causas de ``dimensiones``.
    """

    inicio: int
    fin: int
    causa: str


class Agenda:
    """Ventanas de un turno por equipo, cortadas al fin del turno."""

    def __init__(self, equipos: list[dim.Equipo], fin_turno: int) -> None:
        """Crea la agenda vacía.

        Args:
            equipos: los equipos.
            fin_turno: duración del turno en décimas.
        """
        self.equipos = equipos
        self.fin_turno = fin_turno
        self.ventanas: dict[str, list[Ventana]] = {e.codigo: [] for e in equipos}

    def sumar(self, codigos: Iterable[str], inicio: int, fin: int, causa: str) -> None:
        """Agrega la misma ventana a varios equipos.

        Args:
            codigos: códigos de los equipos.
            inicio: décima en que empieza.
            fin: décima en que termina; se corta al fin del turno.
            causa: la causa.
        """
        if inicio >= self.fin_turno:
            return
        for codigo in codigos:
            self.ventanas[codigo].append(Ventana(inicio, min(fin, self.fin_turno), causa))

    def listar(self, tipo: str | None = None) -> list[str]:
        """Lista los códigos de los equipos.

        Args:
            tipo: ``Pala`` o ``Camión``; sin él, todos.

        Returns:
            Los códigos en el orden de su clave.
        """
        return [e.codigo for e in self.equipos if tipo is None or e.tipo == tipo]


def programar_rutina(parametros: Parametros, agenda: Agenda) -> None:
    """Agrega la inspección de inicio y el refrigerio escalonado de los camiones.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
    """
    eventos = parametros["eventos"]
    agenda.sumar(agenda.listar(), 0, a_decimas(eventos["inspeccion"]), dim.INSPECCION)
    camiones = agenda.listar(dim.CAMION)
    for paridad, clave in ((1, "refrigerio_impar_desde"), (0, "refrigerio_par_desde")):
        grupo = [codigo for codigo in camiones if int(codigo.split("-")[1]) % 2 == paridad]
        inicio = a_decimas(eventos[clave])
        agenda.sumar(grupo, inicio, inicio + a_decimas(eventos["refrigerio"]), dim.REFRIGERIO)


def sortear_voladura(
    parametros: Parametros, agenda: Agenda, turno: dim.Turno, azar: np.random.Generator
) -> None:
    """Agrega la voladura de los turnos A de los días pares, con hora sorteada.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
        turno: el turno.
        azar: el flujo del turno.
    """
    eventos = parametros["eventos"]
    dia = turno.fecha.day
    if turno.letra != dim.TURNO_A or dia % 2 or dia < eventos["voladura_primer_dia"]:
        return
    desde, hasta = eventos["voladura_inicio"]
    paso = eventos["voladura_paso"]
    inicio = a_decimas(desde + paso * int(azar.integers((hasta - desde) // paso + 1)))
    agenda.sumar(agenda.listar(), inicio, inicio + a_decimas(eventos["voladura"]), dim.VOLADURA)


def sortear_fallas(
    parametros: Parametros, agenda: Agenda, tipo: str, azar: np.random.Generator
) -> None:
    """Agrega las fallas de cada equipo: tiempo entre fallas exponencial y reparación uniforme.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
        tipo: ``Pala`` o ``Camión``.
        azar: el flujo del turno.
    """
    eventos = parametros["eventos"]
    clave = "camion" if tipo == dim.CAMION else "pala"
    media = eventos[f"falla_{clave}_media_horas"] * DECIMAS_POR_HORA
    reparacion = eventos[f"falla_{clave}_reparacion_horas"]
    for codigo in agenda.listar(tipo):
        inicio = round(azar.exponential(media))
        while inicio < agenda.fin_turno:
            fin = inicio + sortear_duracion(azar, reparacion, MINUTOS_POR_HORA)
            agenda.sumar([codigo], inicio, fin, dim.FALLA)
            inicio = fin + round(azar.exponential(media))


def sortear_personal(
    parametros: Parametros, agenda: Agenda, turno: dim.Turno, azar: np.random.Generator
) -> None:
    """Agrega el mantenimiento programado del turno A y los camiones sin operador.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
        turno: el turno.
        azar: el flujo del turno.
    """
    eventos = parametros["eventos"]
    camiones = agenda.listar(dim.CAMION)
    if turno.letra == dim.TURNO_A:
        posicion = (turno.fecha - parametros["sector"]["primer_dia"]).days
        agenda.sumar(
            [camiones[posicion]], 0, a_decimas(eventos["mantenimiento"]), dim.MANTENIMIENTO
        )
        camiones = camiones[:posicion] + camiones[posicion + 1 :]
    minimo, maximo = eventos["sin_operador_camiones"]
    cantidad = int(azar.integers(minimo, maximo + 1))
    inspeccion = a_decimas(eventos["inspeccion"])
    for posicion in azar.choice(len(camiones), cantidad, replace=False):
        llegada = sortear_duracion(azar, eventos["sin_operador_horas"], MINUTOS_POR_HORA)
        agenda.sumar([camiones[posicion]], 0, llegada, dim.SIN_OPERADOR)
        agenda.sumar([camiones[posicion]], llegada, llegada + inspeccion, dim.INSPECCION)


def sortear_frentes(parametros: Parametros, agenda: Agenda, azar: np.random.Generator) -> None:
    """Agrega las limpiezas y los cambios de frente de cada pala.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
        azar: el flujo del turno.
    """
    eventos = parametros["eventos"]
    minimo, maximo = eventos["limpiezas_por_pala"]
    desde, hasta = (horas * DECIMAS_POR_HORA for horas in eventos["cambio_frente_inicio_horas"])
    for codigo in agenda.listar(dim.PALA):
        for _ in range(int(azar.integers(minimo, maximo + 1))):
            inicio = int(azar.integers(agenda.fin_turno))
            fin = inicio + sortear_duracion(azar, eventos["limpieza"])
            agenda.sumar([codigo], inicio, fin, dim.LIMPIEZA_FRENTE)
        if azar.random() < eventos["cambio_frente_probabilidad"]:
            inicio = int(azar.integers(desde, hasta + 1))
            fin = inicio + sortear_duracion(azar, eventos["cambio_frente"])
            agenda.sumar([codigo], inicio, fin, dim.CAMBIO_FRENTE)


def sortear_tormentas(
    parametros: Parametros, turnos: list[dim.Turno], semilla: int
) -> dict[int, tuple[int, int]]:
    """Sortea los turnos sin guion con tormenta eléctrica y su ventana.

    Args:
        parametros: los parámetros.
        turnos: los turnos del período.
        semilla: semilla del sector.

    Returns:
        Inicio y fin de la tormenta por clave de turno.
    """
    eventos = parametros["eventos"]
    azar = crear_azar(semilla, "evento.tormenta")
    candidatos = [t.id for t in turnos if not t.es_referencia]
    minimo, maximo = eventos["tormenta_turnos"]
    elegidos = azar.choice(candidatos, int(azar.integers(minimo, maximo + 1)), replace=False)
    fin_turno = a_decimas(parametros["sector"]["minutos_turno"])
    tormentas = {}
    for turno in sorted(int(clave) for clave in elegidos):
        inicio = int(azar.integers(fin_turno))
        tormentas[turno] = (inicio, inicio + sortear_duracion(azar, eventos["tormenta"]))
    return tormentas


def programar_guion(parametros: Parametros, agenda: Agenda, turno: dim.Turno) -> None:
    """Agrega los eventos del turno de referencia, que no sortea ninguno.

    Args:
        parametros: los parámetros.
        agenda: la agenda del turno.
        turno: el turno de referencia.
    """
    guion = parametros["guion"]
    inicio_turno = parametros["sector"][f"inicio_turno_{turno.letra.lower()}"]

    def sumar(codigos: list[str], clave: str, causa: str) -> None:
        inicio, fin = (ubicar_en_turno(hora, inicio_turno) for hora in guion[clave])
        agenda.sumar(codigos, inicio, fin, causa)

    agenda.sumar([guion["mantenimiento_camion"]], 0, agenda.fin_turno, dim.MANTENIMIENTO)
    sumar(agenda.listar(), "voladura", dim.VOLADURA)
    sumar([guion["detencion_camion"]], "detencion", dim.SIN_CAUSA)
    sumar([guion["detencion_camion"]], "falla", dim.FALLA)
    sumar([guion["cambio_frente_pala"]], "cambio_frente", dim.CAMBIO_FRENTE)
    sumar([guion["limpieza_pala"]], "limpieza", dim.LIMPIEZA_FRENTE)


def programar_periodo(
    parametros: Parametros, turnos: list[dim.Turno], semilla: int
) -> dict[int, dict[str, list[Ventana]]]:
    """Programa las ventanas de todos los turnos.

    Args:
        parametros: los parámetros.
        turnos: los turnos del período.
        semilla: semilla del sector.

    Returns:
        Por clave de turno, las ventanas de cada equipo.
    """
    equipos = dim.listar_equipos(parametros)
    fin_turno = a_decimas(parametros["sector"]["minutos_turno"])
    tormentas = sortear_tormentas(parametros, turnos, semilla)
    periodo = {}
    for turno in turnos:
        agenda = Agenda(equipos, fin_turno)
        programar_rutina(parametros, agenda)
        if turno.es_referencia:
            programar_guion(parametros, agenda, turno)
        else:
            azar = crear_azar(semilla, f"evento.turno{turno.id:02d}")
            sortear_voladura(parametros, agenda, turno, azar)
            sortear_fallas(parametros, agenda, dim.CAMION, azar)
            sortear_fallas(parametros, agenda, dim.PALA, azar)
            sortear_personal(parametros, agenda, turno, azar)
            sortear_frentes(parametros, agenda, azar)
        if turno.id in tormentas:
            agenda.sumar(agenda.listar(), *tormentas[turno.id], dim.TORMENTA)
        periodo[turno.id] = agenda.ventanas
    return periodo
