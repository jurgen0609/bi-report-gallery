"""Simula la historia de ingresos, salidas y plazas, mes a mes.

El total de salidas de cada estrato sale de las probabilidades, con un acumulador que arrastra la
fracción; la semilla solo decide quién sale (ADR 0008).

Entradas  : los parámetros y la semilla del sector.
Salidas   : las personas y las plazas de toda la historia.
"""

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

from generadores.comun.azar import crear_azar, repartir_entero
from generadores.salud.parametros import Parametros
from generadores.salud.plazas import (
    Plaza,
    listar_celdas,
    pesar_celdas,
    programar_ampliaciones,
    sortear_dias,
)
from generadores.salud.reglas import UN_DIA, listar_cierres, sumar_meses

ID_MOTIVO_NO_RENOVADO = 4
# Fracción inicial del acumulador: el total de cada estrato se redondea al entero más cercano.
MEDIA_UNIDAD = 0.5
ESCALA_PESO = 10**9
PORCIENTO = 100
MESES_PRIMER_ANIO = 12
MES_FIN_PRIMERO = 6
MES_FIN_RENOVACION = 18


@dataclass
class Persona:
    """Una persona de la planilla.

    Attributes:
        servicio: clave del servicio.
        grupo: clave del grupo.
        ingreso: primer día de trabajo.
        salida: último día; vacío si sigue vigente en el corte.
        motivo: clave del motivo de salida.
        codigo: código sintético, que se asigna al final por fecha de ingreso.
    """

    servicio: int
    grupo: int
    ingreso: date
    salida: date | None = None
    motivo: int | None = None
    codigo: str = ""


@dataclass(frozen=True)
class Riesgo:
    """Probabilidad de que una persona salga en un tramo de antigüedad que empieza en el mes.

    Attributes:
        persona: quién.
        mes_antiguedad: número del mes de antigüedad, desde 1.
        probabilidad: entre 0 y 1.
        no_renovado: la salida ocurre al vencer el contrato.
    """

    persona: Persona
    mes_antiguedad: int
    probabilidad: float
    no_renovado: bool = False


def calcular_probabilidad(
    parametros: Parametros, persona: Persona, mes_antiguedad: int, inicio: date
) -> float:
    """Calcula la probabilidad de salida de un mes de antigüedad, sin el contrato no renovado.

    Args:
        parametros: los parámetros.
        persona: la persona.
        mes_antiguedad: número del mes de antigüedad, desde 1.
        inicio: primer día de ese mes de antigüedad.

    Returns:
        La probabilidad entre 0 y 1.
    """
    salida = parametros["salida"]
    etapa = "alza" if inicio >= parametros["sector"]["inicio_alza"] else "base"
    if mes_antiguedad <= MESES_PRIMER_ANIO:
        corta = persona.ingreso >= parametros["sector"]["ingreso_corta_permanencia"]
        curva = salida["primer_anio_corta" if corta else "primer_anio"]
        tramo, probabilidad = "primer", curva[mes_antiguedad - 1]
    else:
        tramo, probabilidad = "resto", salida[f"resto_{etapa}"]
    nombre = parametros["servicio"][persona.servicio - 1]["nombre"]
    return probabilidad * parametros["multiplicador"][nombre][f"{tramo}_{etapa}"] / PORCIENTO


def listar_riesgos(parametros: Parametros, persona: Persona, cierre: date) -> list[Riesgo]:
    """Lista los riesgos de salida del mes de antigüedad que empieza en el mes del cierre.

    Args:
        parametros: los parámetros.
        persona: una persona vigente que ya ingresó o ingresa en el mes.
        cierre: fin del mes que se simula.

    Returns:
        El riesgo corriente y, al vencer un contrato, el de no renovación.
    """
    ingreso = persona.ingreso
    mes = (cierre.year - ingreso.year) * MESES_PRIMER_ANIO + cierre.month - ingreso.month + 1
    inicio = sumar_meses(ingreso, mes - 1)
    probabilidad = calcular_probabilidad(parametros, persona, mes, inicio)
    if mes == MES_FIN_PRIMERO:
        parte = parametros["salida"]["no_renovado_mes_6_pct"] / PORCIENTO
        return [
            Riesgo(persona, mes, probabilidad * (1 - parte)),
            Riesgo(persona, mes, probabilidad * parte, no_renovado=True),
        ]
    if mes == MES_FIN_RENOVACION:
        nombre = parametros["servicio"][persona.servicio - 1]["nombre"]
        etapa = "alza" if inicio >= parametros["sector"]["inicio_alza"] else "base"
        adicional = parametros["salida"]["no_renovado_mes_18"] / PORCIENTO
        adicional *= parametros["multiplicador"][nombre][f"resto_{etapa}"]
        return [
            Riesgo(persona, mes, probabilidad),
            Riesgo(persona, mes, adicional, no_renovado=True),
        ]
    return [Riesgo(persona, mes, probabilidad)]


def sortear_sin_reemplazo(
    azar: np.random.Generator, riesgos: list[Riesgo], cantidad: int
) -> list[Riesgo]:
    """Elige riesgos según su probabilidad, sin repetir.

    Los pesos pasan a enteros para que el sorteo dé lo mismo en cualquier procesador.

    Args:
        azar: flujo de la salida.
        riesgos: los candidatos.
        cantidad: cuántos elegir.

    Returns:
        Los elegidos.
    """
    candidatos = [r for r in riesgos if r.probabilidad > 0]
    elegidos = []
    for _ in range(min(cantidad, len(candidatos))):
        acumulado = np.cumsum([int(r.probabilidad * ESCALA_PESO) + 1 for r in candidatos])
        sorteo = int(azar.integers(acumulado[-1]))
        elegidos.append(candidatos.pop(int(np.searchsorted(acumulado, sorteo, side="right"))))
    return elegidos


class Hospital:
    """Historia del hospital: la foto de apertura y la simulación mensual."""

    def __init__(self, parametros: Parametros, semilla: int) -> None:
        """Prepara los flujos de azar y los acumuladores.

        Args:
            parametros: los parámetros.
            semilla: semilla del sector.
        """
        self.parametros = parametros
        self.corte = parametros["sector"]["corte"]
        self.personas: list[Persona] = []
        self.plazas: list[Plaza] = []
        self.arrastre: dict[tuple, float] = defaultdict(lambda: MEDIA_UNIDAD)
        self.motivos_usados: dict[tuple, list[int]] = defaultdict(
            lambda: [0] * len(parametros["motivo"])
        )
        flujos = ("apertura", "salida", "fecha_salida", "motivo", "cobertura", "ampliacion")
        self.azar = {flujo: crear_azar(semilla, f"salud.{flujo}") for flujo in flujos}

    def simular(self) -> None:
        """Arma la foto de apertura y recorre los meses hasta el corte."""
        sector = self.parametros["sector"]
        cierres = listar_cierres(sector["primer_mes"], self.corte)
        ampliaciones = programar_ampliaciones(self.azar["ampliacion"], self.parametros, cierres)
        self.abrir_hospital()
        for cierre in cierres:
            for plaza in ampliaciones[cierre]:
                self.abrir_plaza(plaza)
            self.simular_salidas(cierre)

    def abrir_hospital(self) -> None:
        """Crea la dotación y las plazas abiertas de la foto de apertura."""
        parametros = self.parametros
        apertura = parametros["sector"]["apertura"]
        celdas = listar_celdas(parametros)
        pesos = pesar_celdas(parametros)
        dotacion = repartir_entero(parametros["hospital"]["dotacion_apertura"], pesos)
        antiguedades = self.repartir_antiguedad(sum(dotacion))
        orden = iter(self.azar["apertura"].permutation(len(antiguedades)))
        for (servicio, grupo), cantidad in zip(celdas, dotacion, strict=True):
            for _ in range(cantidad):
                mes = sumar_meses(apertura.replace(day=1), -antiguedades[next(orden)])
                ultimo = sumar_meses(mes, 1) - UN_DIA
                dia = int(self.azar["apertura"].integers(1, ultimo.day + 1))
                self.personas.append(Persona(servicio, grupo, mes.replace(day=dia)))
        abiertas = repartir_entero(parametros["hospital"]["plazas_abiertas_apertura"], pesos)
        for (servicio, grupo), cantidad in zip(celdas, abiertas, strict=True):
            for _ in range(cantidad):
                dia = int(self.azar["apertura"].integers(1, apertura.day + 1))
                self.abrir_plaza(Plaza(servicio, grupo, apertura.replace(day=dia)))

    def repartir_antiguedad(self, dotacion: int) -> list[int]:
        """Asigna a la dotación de apertura sus meses de antigüedad según la curva de salida.

        Args:
            dotacion: personas de la foto.

        Returns:
            Un valor por persona.
        """
        salida = self.parametros["salida"]
        permanencia = 1.0
        pesos = []
        for mes in range(self.parametros["hospital"]["antiguedad_maxima_meses"] + 1):
            pesos.append(permanencia)
            tasa = salida["primer_anio"][mes] if mes < MESES_PRIMER_ANIO else salida["resto_base"]
            permanencia *= 1 - tasa / PORCIENTO
        cantidades = repartir_entero(dotacion, pesos)
        return [mes for mes, cantidad in enumerate(cantidades) for _ in range(cantidad)]

    def abrir_plaza(self, plaza: Plaza) -> None:
        """Registra una plaza y, si se cubre antes del corte, a quien ingresa en ella.

        Args:
            plaza: la plaza recién abierta.
        """
        dias = sortear_dias(self.azar["cobertura"], self.parametros, plaza.apertura)
        ingreso = plaza.apertura + timedelta(days=dias)
        if ingreso <= self.corte:
            plaza.cobertura = ingreso
            self.personas.append(Persona(plaza.servicio, plaza.grupo, ingreso))
        self.plazas.append(plaza)

    def simular_salidas(self, cierre: date) -> None:
        """Decide quién sale en los meses de antigüedad que empiezan en el mes.

        Args:
            cierre: fin del mes.
        """
        estratos: dict[tuple, list[Riesgo]] = defaultdict(list)
        for persona in self.personas:
            if persona.salida is not None or persona.ingreso > cierre:
                continue
            for riesgo in listar_riesgos(self.parametros, persona, cierre):
                tramo = "primer" if riesgo.mes_antiguedad <= MESES_PRIMER_ANIO else "resto"
                clave = (not riesgo.no_renovado, persona.servicio, persona.grupo, tramo)
                estratos[clave].append(riesgo)
        elegidos = []
        salen: set[int] = set()
        # Primero los contratos no renovados: su fecha la fija el vencimiento.
        for clave in sorted(estratos):
            libres = [r for r in estratos[clave] if id(r.persona) not in salen]
            self.arrastre[clave] += sum(r.probabilidad for r in libres)
            cantidad = int(self.arrastre[clave])
            self.arrastre[clave] -= cantidad
            nuevos = sortear_sin_reemplazo(self.azar["salida"], libres, cantidad)
            salen.update(id(r.persona) for r in nuevos)
            elegidos.extend(nuevos)
        for indice in self.azar["motivo"].permutation(len(elegidos)):
            self.registrar_salida(elegidos[indice])

    def registrar_salida(self, riesgo: Riesgo) -> None:
        """Fija la fecha y el motivo de una salida y abre su plaza.

        Args:
            riesgo: el riesgo elegido.
        """
        persona = riesgo.persona
        desde = sumar_meses(persona.ingreso, riesgo.mes_antiguedad - 1)
        hasta = sumar_meses(persona.ingreso, riesgo.mes_antiguedad)
        if riesgo.no_renovado:
            salida = hasta - UN_DIA
        else:
            dias = int(self.azar["fecha_salida"].integers(1, (hasta - desde).days + 1))
            salida = desde + timedelta(days=dias)
        if salida > self.corte:
            return
        persona.salida = salida
        persona.motivo = (
            ID_MOTIVO_NO_RENOVADO
            if riesgo.no_renovado
            else self.elegir_motivo(persona.servicio, salida)
        )
        self.abrir_plaza(Plaza(persona.servicio, persona.grupo, salida))

    def elegir_motivo(self, servicio: int, salida: date) -> int:
        """Elige el motivo que más se ha quedado atrás de su peso en el servicio.

        Args:
            servicio: clave del servicio.
            salida: último día; decide qué pesos aplican.

        Returns:
            La clave del motivo.
        """
        reparto = self.parametros["reparto_motivo"]
        es_alza = salida >= self.parametros["sector"]["inicio_alza"]
        nombre = self.parametros["servicio"][servicio - 1]["nombre"]
        pesos = reparto["alza"].get(nombre, reparto["base"]) if es_alza else reparto["base"]
        usados = self.motivos_usados[servicio, es_alza]
        total = sum(usados) + 1
        deuda = [
            peso * total - PORCIENTO * usado for peso, usado in zip(pesos, usados, strict=True)
        ]
        elegido = max(range(len(pesos)), key=lambda i: (deuda[i] if pesos[i] else -1, -i))
        usados[elegido] += 1
        return elegido + 1


def simular_historia(parametros: Parametros, semilla: int) -> tuple[list[Persona], list[Plaza]]:
    """Simula la historia completa y deja personas y plazas en orden de fecha.

    Args:
        parametros: los parámetros.
        semilla: semilla del sector.

    Returns:
        Las personas, con su código, y las plazas.
    """
    hospital = Hospital(parametros, semilla)
    hospital.simular()
    personas = sorted(hospital.personas, key=lambda p: (p.ingreso, p.servicio, p.grupo))
    for posicion, persona in enumerate(personas, start=1):
        persona.codigo = f"E{posicion:05d}"
    plazas = sorted(hospital.plazas, key=lambda p: (p.apertura, p.servicio, p.grupo))
    return personas, plazas
