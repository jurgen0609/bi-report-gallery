"""Convierte lo simulado en los hechos de ciclos y de estados.

Entradas  : los resultados de la simulación de cada turno.
Salidas   : las tablas ciclo (una fila por ciclo que terminó su carga) y estado (una fila por
            intervalo de un equipo), con fechas, claves de las dimensiones y minutos con un
            decimal.
"""

from collections.abc import Mapping
from datetime import datetime, timedelta
from decimal import Decimal

import pyarrow as pa

from generadores.mineria import dimensiones as dim
from generadores.mineria.parametros import (
    DECIMAS_POR_HORA,
    SEGUNDOS_POR_DECIMA,
    Parametros,
)
from generadores.mineria.simulacion import Ciclo, Intervalo, ResultadoTurno

FASES_DEL_CICLO = ("ColaPala", "Carga", "Acarreo", "ColaDestino", "Descarga", "Retorno")
TIPO_MINUTOS = pa.decimal128(5, 1)
TIPO_FECHA_HORA = pa.timestamp("ms")


def fechar(turno: dim.Turno, decimas: int | None) -> datetime | None:
    """Convierte una posición dentro del turno en fecha y hora.

    Args:
        turno: el turno.
        decimas: décimas de minuto desde su inicio, o vacío.

    Returns:
        La fecha y hora, o vacío.
    """
    if decimas is None:
        return None
    return turno.inicio + timedelta(seconds=decimas * SEGUNDOS_POR_DECIMA)


def a_minutos(decimas: int | None) -> Decimal | None:
    """Expresa décimas de minuto como minutos con un decimal.

    Args:
        decimas: la duración, o vacío.

    Returns:
        Los minutos, o vacío.
    """
    return None if decimas is None else Decimal(decimas).scaleb(-1)


def armar_fila_ciclo(
    turno: dim.Turno, ciclo: Ciclo, claves: Mapping[str, Mapping[str, int]], material: str
) -> dict:
    """Arma la fila de un ciclo.

    Args:
        turno: el turno.
        ciclo: el ciclo.
        claves: claves de equipo y de destino por nombre.
        material: material del camión.

    Returns:
        La fila.
    """
    descargo = ciclo.fin_descarga is not None
    return {
        "IdTurno": turno.id,
        "IdEquipo": claves["equipo"][ciclo.camion],
        "IdPala": claves["equipo"][ciclo.pala],
        "IdDestino": claves["destino"][ciclo.destino],
        # La hora del ciclo es la de su descarga: ahí cuentan sus toneladas.
        "IdHora": ciclo.fin_descarga // DECIMAS_POR_HORA + 1 if descargo else None,
        "Material": material,
        "FechaHoraLlegadaPala": fechar(turno, ciclo.llegada_pala),
        "FechaHoraInicioCarga": fechar(turno, ciclo.inicio_carga),
        "FechaHoraFinCarga": fechar(turno, ciclo.fin_carga),
        "FechaHoraLlegadaDestino": fechar(turno, ciclo.llegada_destino),
        "FechaHoraFinDescarga": fechar(turno, ciclo.fin_descarga),
        "MinutosColaPala": a_minutos(ciclo.cola_pala),
        "MinutosCarga": a_minutos(ciclo.carga),
        "MinutosAcarreo": a_minutos(ciclo.acarreo if ciclo.llegada_destino else None),
        "MinutosColaDestino": a_minutos(ciclo.cola_destino if descargo else None),
        "MinutosDescarga": a_minutos(ciclo.descarga if descargo else None),
        "MinutosRetorno": a_minutos(ciclo.retorno if ciclo.retorno_completo else None),
        "Toneladas": ciclo.toneladas,
    }


def armar_esquema_ciclo() -> pa.Schema:
    """Define los tipos del hecho de ciclos.

    Returns:
        El esquema.
    """
    claves = [(nombre, pa.int8()) for nombre in ("IdTurno", "IdEquipo", "IdPala")]
    claves += [("IdDestino", pa.int8()), ("IdHora", pa.int8()), ("Material", pa.string())]
    momentos = ("LlegadaPala", "InicioCarga", "FinCarga", "LlegadaDestino", "FinDescarga")
    fechas = [(f"FechaHora{momento}", TIPO_FECHA_HORA) for momento in momentos]
    minutos = [(f"Minutos{fase}", TIPO_MINUTOS) for fase in FASES_DEL_CICLO]
    return pa.schema([*claves, *fechas, *minutos, ("Toneladas", pa.int32())])


def armar_fila_estado(
    turno: dim.Turno, intervalo: Intervalo, claves: Mapping[str, Mapping[str, int]]
) -> dict:
    """Arma la fila de un intervalo de estado.

    Args:
        turno: el turno.
        intervalo: el intervalo.
        claves: claves de equipo por código.

    Returns:
        La fila.
    """
    categoria = dict(dim.CAUSAS)[intervalo.causa]
    return {
        "IdTurno": turno.id,
        "IdEquipo": claves["equipo"][intervalo.equipo],
        "IdCategoria": dim.ID_CATEGORIA[categoria],
        "IdCausa": dim.ID_CAUSA[intervalo.causa],
        "Lugar": intervalo.lugar,
        "FechaHoraInicio": fechar(turno, intervalo.inicio),
        "FechaHoraFin": fechar(turno, intervalo.fin),
        "FechaHoraFinPrevisto": fechar(turno, intervalo.fin_previsto),
        "Minutos": a_minutos(intervalo.fin - intervalo.inicio),
    }


ESQUEMA_ESTADO = pa.schema(
    [
        ("IdTurno", pa.int8()),
        ("IdEquipo", pa.int8()),
        ("IdCategoria", pa.int8()),
        ("IdCausa", pa.int8()),
        ("Lugar", pa.string()),
        ("FechaHoraInicio", TIPO_FECHA_HORA),
        ("FechaHoraFin", TIPO_FECHA_HORA),
        ("FechaHoraFinPrevisto", TIPO_FECHA_HORA),
        ("Minutos", TIPO_MINUTOS),
    ]
)


def construir_hechos(
    parametros: Parametros,
    turnos: list[dim.Turno],
    resultados: Mapping[int, ResultadoTurno],
) -> dict[str, pa.Table]:
    """Arma los hechos de ciclos y de estados de todo el período.

    Args:
        parametros: los parámetros.
        turnos: los turnos.
        resultados: lo simulado, por clave de turno.

    Returns:
        Las tablas ``ciclo`` y ``estado``.
    """
    equipos = dim.listar_equipos(parametros)
    materiales = {e.codigo: e.material for e in equipos}
    claves = {
        "equipo": {e.codigo: e.id for e in equipos},
        "destino": {d["nombre"]: i for i, d in enumerate(parametros["destino"], start=1)},
    }
    ciclos = [
        armar_fila_ciclo(turno, ciclo, claves, materiales[ciclo.camion])
        for turno in turnos
        for ciclo in resultados[turno.id].ciclos
    ]
    estados = [
        armar_fila_estado(turno, intervalo, claves)
        for turno in turnos
        for intervalo in resultados[turno.id].intervalos
    ]
    return {
        "ciclo": pa.Table.from_pylist(ciclos, schema=armar_esquema_ciclo()),
        "estado": pa.Table.from_pylist(estados, schema=ESQUEMA_ESTADO),
    }
