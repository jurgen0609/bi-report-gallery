"""Calcula las cifras de control C1 a C13 desde las filas que se escriben, y los rangos.

Entradas  : las tablas finales del sector y los parámetros.
Salidas   : cada cifra por su código, en toneladas, minutos, claves, filas o puntos porcentuales,
            y los rangos firmados que las cifras de la simulación tienen que respetar.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pyarrow as pa

from generadores.mineria import dimensiones as dim
from generadores.mineria.parametros import (
    MINUTOS_POR_HORA,
    SEGUNDOS_POR_DECIMA,
    Parametros,
    a_decimas,
    ubicar_en_turno,
)

CERO = Decimal("0.0")


def redondear(valor: Fraction, decimales: int = 2) -> Decimal:
    """Convierte una fracción exacta en decimal.

    Args:
        valor: la fracción.
        decimales: decimales del resultado.

    Returns:
        El número redondeado con la mitad hacia arriba.
    """
    exacto = Decimal(valor.numerator) / Decimal(valor.denominator)
    return exacto.quantize(Decimal(1).scaleb(-decimales), ROUND_HALF_UP)


def medir_minutos(desde: datetime, hasta: datetime) -> Decimal:
    """Mide un lapso en minutos con un decimal.

    Args:
        desde: primer instante.
        hasta: último instante.

    Returns:
        Los minutos; cero si ``hasta`` no pasa de ``desde``.
    """
    segundos = int((hasta - desde).total_seconds())
    return Decimal(max(segundos, 0) // SEGUNDOS_POR_DECIMA).scaleb(-1)


class Sector:
    """Filas del sector con los nombres resueltos y el turno de referencia aparte."""

    def __init__(self, parametros: Parametros, tablas: Mapping[str, pa.Table]) -> None:
        """Lee las tablas.

        Args:
            parametros: los parámetros.
            tablas: las tablas del sector por nombre.
        """
        self.parametros = parametros
        equipos = tablas["equipo"].to_pylist()
        self.codigos = {e["IdEquipo"]: e["CodigoEquipo"] for e in equipos}
        self.claves = {e["CodigoEquipo"]: e["IdEquipo"] for e in equipos}
        self.camiones = {e["IdEquipo"] for e in equipos if e["Tipo"] == dim.CAMION}
        self.causas = {c["IdCausa"]: c["NombreCausa"] for c in tablas["causa"].to_pylist()}
        self.categorias = {c["IdCategoria"]: c for c in tablas["categoria"].to_pylist()}
        self.destinos = {d["IdDestino"]: d for d in tablas["destino"].to_pylist()}
        self.estados = tablas["estado"].to_pylist()
        self.ciclos = tablas["ciclo"].to_pylist()
        self.plan = tablas["plan_hora"].to_pylist()
        referencia = next(t for t in tablas["turno"].to_pylist() if t["EsReferencia"])
        self.referencia = referencia["IdTurno"]
        sector = parametros["sector"]
        inicio = sector[f"inicio_turno_{referencia['Letra'].lower()}"]
        decimas = ubicar_en_turno(parametros["guion"]["corte"], inicio)
        self.corte = referencia["FechaHoraInicio"] + timedelta(
            seconds=decimas * SEGUNDOS_POR_DECIMA
        )
        self.fin = referencia["FechaHoraFin"]
        self.horas_cerradas = decimas // a_decimas(MINUTOS_POR_HORA)

    def filtrar_referencia(self, filas: Iterable[dict]) -> list[dict]:
        """Deja las filas del turno de referencia.

        Args:
            filas: filas con ``IdTurno``.

        Returns:
            Las filas.
        """
        return [f for f in filas if f["IdTurno"] == self.referencia]

    def sumar_minutos(
        self, causa: str, equipo: str | None = None, hasta_corte: bool = False
    ) -> Decimal:
        """Suma los minutos de una causa en el turno de referencia.

        Args:
            causa: nombre de la causa.
            equipo: código del equipo; sin él, todos.
            hasta_corte: si cuenta solo hasta la hora de corte.

        Returns:
            Los minutos.
        """
        total = CERO
        for estado in self.filtrar_referencia(self.estados):
            if self.causas[estado["IdCausa"]] != causa:
                continue
            if equipo and self.codigos[estado["IdEquipo"]] != equipo:
                continue
            fin = estado["FechaHoraFin"]
            if hasta_corte:
                fin = min(fin, self.corte)
            total += medir_minutos(estado["FechaHoraInicio"], fin)
        return total

    def medir_flota(
        self, estados: Iterable[dict], hasta: datetime | None = None
    ) -> tuple[Decimal, Decimal]:
        """Calcula disponibilidad física y uso de la disponibilidad de los camiones.

        Args:
            estados: intervalos de estado.
            hasta: instante en que se corta cada intervalo; sin él, entero.

        Returns:
            Los dos porcentajes.
        """
        programado = disponible = operativo = CERO
        for estado in estados:
            if estado["IdEquipo"] not in self.camiones:
                continue
            fin = min(estado["FechaHoraFin"], hasta) if hasta else estado["FechaHoraFin"]
            minutos = medir_minutos(estado["FechaHoraInicio"], fin)
            categoria = self.categorias[estado["IdCategoria"]]
            programado += minutos if categoria["EsProgramado"] else CERO
            disponible += minutos if categoria["EsDisponible"] else CERO
            operativo += minutos if categoria["EsOperativo"] else CERO
        return (
            redondear(Fraction(disponible) * 100 / Fraction(programado)),
            redondear(Fraction(operativo) * 100 / Fraction(disponible)),
        )


def calcular_plan(sector: Sector) -> dict[str, int]:
    """Calcula C1, C2 y C4.

    Args:
        sector: las filas.

    Returns:
        El plan del turno y al corte, en total y por pala, y el del período.
    """
    del_turno = sector.filtrar_referencia(sector.plan)
    al_corte = [f for f in del_turno if f["IdHora"] <= sector.horas_cerradas]
    cifras = {
        "c01_plan_turno_t": sum(f["Toneladas"] for f in del_turno),
        "c02_plan_corte_t": sum(f["Toneladas"] for f in al_corte),
        "c04_plan_periodo_t": sum(f["Toneladas"] for f in sector.plan),
    }
    for codigo, filas in (("c01_plan_turno", del_turno), ("c02_plan_corte", al_corte)):
        for pala in sector.parametros["pala"]:
            clave = sector.claves[pala["codigo"]]
            sufijo = pala["codigo"].replace("-", "").lower()
            cifras[f"{codigo}_{sufijo}_t"] = sum(
                f["Toneladas"] for f in filas if f["IdPala"] == clave
            )
    return cifras


def calcular_calendario(sector: Sector, minutos_turno: int) -> dict[str, Decimal | int]:
    """Calcula C3 y C6.

    Args:
        sector: las filas.
        minutos_turno: duración de un turno.

    Returns:
        El tiempo calendario del período, el menor y el mayor por equipo y turno, y cuántos
        equipos y turnos no suman el turno entero.
    """
    por_equipo: dict[tuple[int, int], Decimal] = defaultdict(lambda: CERO)
    for estado in sector.estados:
        por_equipo[estado["IdTurno"], estado["IdEquipo"]] += estado["Minutos"]
    return {
        "c03_calendario_periodo_min": sum(por_equipo.values()),
        "c03_calendario_menor_min": min(por_equipo.values()),
        "c03_calendario_mayor_min": max(por_equipo.values()),
        "c06_equipos_turno_incompletos": sum(m != minutos_turno for m in por_equipo.values()),
    }


def calcular_toneladas(sector: Sector) -> dict[str, int]:
    """Calcula C5: las toneladas del turno de referencia por pala y por destino, y las del período.

    Args:
        sector: las filas.

    Returns:
        Las toneladas.
    """
    del_turno = sector.filtrar_referencia(sector.ciclos)
    cifras = {
        "c05_toneladas_turno_t": sum(c["Toneladas"] for c in del_turno),
        "c05_toneladas_periodo_t": sum(c["Toneladas"] for c in sector.ciclos),
    }
    for pala in sector.parametros["pala"]:
        sufijo = pala["codigo"].replace("-", "").lower()
        clave = sector.claves[pala["codigo"]]
        cifras[f"c05_toneladas_turno_{sufijo}_t"] = sum(
            c["Toneladas"] for c in del_turno if c["IdPala"] == clave
        )
    for clave in sector.destinos:
        cifras[f"c05_toneladas_turno_destino{clave}_t"] = sum(
            c["Toneladas"] for c in del_turno if c["IdDestino"] == clave
        )
    return cifras


def calcular_eventos(sector: Sector) -> dict[str, Decimal]:
    """Calcula C7: los minutos de los eventos del guion.

    Args:
        sector: las filas.

    Returns:
        Los minutos de cada evento.
    """
    guion = sector.parametros["guion"]
    return {
        "c07_voladura_min": sector.sumar_minutos(dim.VOLADURA),
        "c07_detencion_corte_min": sector.sumar_minutos(
            dim.SIN_CAUSA, guion["detencion_camion"], hasta_corte=True
        ),
        "c07_cambio_frente_corte_min": sector.sumar_minutos(
            dim.CAMBIO_FRENTE, guion["cambio_frente_pala"], hasta_corte=True
        ),
        "c07_limpieza_min": sector.sumar_minutos(dim.LIMPIEZA_FRENTE, guion["limpieza_pala"]),
        "c07_mantenimiento_min": sector.sumar_minutos(
            dim.MANTENIMIENTO, guion["mantenimiento_camion"]
        ),
        "c07_refrigerio_min": sector.sumar_minutos(dim.REFRIGERIO),
    }


def calcular_acciones(sector: Sector) -> dict[str, Decimal | int]:
    """Calcula C10: la lista de acción del turno de referencia en la hora de corte.

    El estado de un equipo en el corte es el del intervalo que llega hasta ese instante.

    Args:
        sector: las filas.

    Returns:
        Las filas de la lista, la clave del equipo de cada regla (cero si no se cumple) y la
        medida que dispara A2 y A3.
    """
    reglas = {r["codigo"]: r for r in sector.parametros["regla"]}
    corte = sector.corte
    al_corte = [
        e
        for e in sector.filtrar_referencia(sector.estados)
        if e["FechaHoraInicio"] < corte <= e["FechaHoraFin"]
    ]
    acciones: dict[str, list[int]] = {codigo: [] for codigo in reglas}
    colas: dict[str, list[Decimal]] = defaultdict(list)
    for estado in al_corte:
        causa = sector.causas[estado["IdCausa"]]
        desde_hace = medir_minutos(estado["FechaHoraInicio"], corte)
        if causa == dim.SIN_CAUSA and desde_hace >= reglas["A1"]["umbral_minutos"]:
            acciones["A1"].append(estado["IdEquipo"])
        if causa == dim.COLA_PALA:
            colas[estado["Lugar"].removeprefix("Frente ")].append(desde_hace)
        fin = estado["FechaHoraFinPrevisto"]
        if fin and fin > corte and medir_minutos(corte, fin) <= reglas["A4"]["umbral_minutos"]:
            acciones["A4"].append(estado["IdEquipo"])
    camiones_en_cola, espera = 0, CERO
    for pala, esperas in sorted(colas.items()):
        cumple_cola = len(esperas) >= reglas["A2"]["umbral_camiones"]
        if cumple_cola and max(esperas) >= reglas["A2"]["umbral_minutos"]:
            acciones["A2"].append(sector.claves[pala])
            camiones_en_cola, espera = len(esperas), max(esperas)
    lentos = listar_acarreos_lentos(sector, reglas["A3"]["umbral_porcentaje"])
    acciones["A3"] = [equipo for equipo, _ in lentos]
    cifras = {
        "c10_filas": sum(len(equipos) for equipos in acciones.values()),
        "c10_a2_camiones_en_cola": camiones_en_cola,
        "c10_a2_espera_mayor_min": espera,
        "c10_a3_desvio_pct": redondear(max((d for _, d in lentos), default=Fraction(0)), 1),
    }
    for codigo, equipos in acciones.items():
        cifras[f"c10_{codigo.lower()}_id_equipo"] = min(equipos, default=0)
    return cifras


def listar_acarreos_lentos(sector: Sector, umbral: int) -> list[tuple[int, Fraction]]:
    """Lista los camiones cuyo acarreo medio de la última hora pasa el estándar en el umbral.

    Args:
        sector: las filas.
        umbral: porcentaje sobre el acarreo estándar.

    Returns:
        Clave del camión y desvío en porcentaje.
    """
    desde = sector.corte - timedelta(minutes=MINUTOS_POR_HORA)
    desvios: dict[int, list[Fraction]] = defaultdict(list)
    for ciclo in sector.filtrar_referencia(sector.ciclos):
        llegada = ciclo["FechaHoraLlegadaDestino"]
        if llegada is None or not desde <= llegada < sector.corte:
            continue
        estandar = sector.destinos[ciclo["IdDestino"]]["AcarreoEstandarMinutos"]
        desvios[ciclo["IdEquipo"]].append(
            (Fraction(ciclo["MinutosAcarreo"]) / Fraction(estandar) - 1) * 100
        )
    medios = [(equipo, sum(v) / len(v)) for equipo, v in sorted(desvios.items())]
    return [(equipo, desvio) for equipo, desvio in medios if desvio >= umbral]


def calcular_cifras(
    parametros: Parametros, tablas: Mapping[str, pa.Table]
) -> dict[str, Decimal | int]:
    """Calcula C1 a C13 desde las tablas finales.

    Args:
        parametros: los parámetros.
        tablas: las tablas del sector por nombre.

    Returns:
        Cada cifra por su código.
    """
    sector = Sector(parametros, tablas)
    minutos_turno = parametros["sector"]["minutos_turno"]
    disponibilidad_corte, uso_corte = sector.medir_flota(
        sector.filtrar_referencia(sector.estados), sector.corte
    )
    disponibilidad, uso = sector.medir_flota(
        e for e in sector.estados if e["IdTurno"] != sector.referencia
    )
    al_corte = sum(
        c["Toneladas"]
        for c in sector.filtrar_referencia(sector.ciclos)
        if c["FechaHoraFinDescarga"] and c["FechaHoraFinDescarga"] < sector.corte
    )
    plan = calcular_plan(sector)
    sin_guion = [c for c in sector.ciclos if c["IdTurno"] != sector.referencia]
    turnos_sin_guion = len({f["IdTurno"] for f in sector.plan}) - 1
    horas_restantes = Fraction(medir_minutos(sector.corte, sector.fin)) / MINUTOS_POR_HORA
    return {
        **plan,
        **calcular_calendario(sector, minutos_turno),
        **calcular_toneladas(sector),
        **calcular_eventos(sector),
        "c08_disponibilidad_corte_pct": disponibilidad_corte,
        "c09_uso_corte_pct": uso_corte,
        **calcular_acciones(sector),
        "c11_toneladas_corte_t": al_corte,
        "c12_cumplimiento_pct": redondear(
            Fraction(
                sum(c["Toneladas"] for c in sin_guion) * 100,
                turnos_sin_guion * plan["c01_plan_turno_t"],
            )
        ),
        "c12_disponibilidad_pct": disponibilidad,
        "c12_uso_pct": uso,
        "c13_ritmo_requerido_tph": redondear(
            Fraction(plan["c01_plan_turno_t"] - al_corte) / horas_restantes
        ),
    }


def calcular_rangos(parametros: Parametros) -> dict[str, dict[str, str]]:
    """Expresa los rangos firmados de la spec como texto.

    Args:
        parametros: los parámetros.

    Returns:
        Mínimo y máximo de cada cifra que sale de la simulación.
    """
    return {
        codigo: {"minimo": str(minimo), "maximo": str(maximo)}
        for codigo, (minimo, maximo) in parametros["rangos"].items()
    }
