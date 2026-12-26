"""Arma las cargas mensuales del origen y les siembra los errores de la sección 9.

El origen guarda el estado actual: cada carga es una foto de sus tablas al fin de mes. Cada error
es una fila de más o se corrige en la carga siguiente, y la carga del corte no lleva ninguno.

Entradas  : las personas, los contratos y las plazas limpias, los parámetros y la semilla.
Salidas   : las filas de cada carga y la lista de los errores sembrados.
"""

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np

from generadores.comun.azar import crear_azar
from generadores.salud.contratos import Contrato
from generadores.salud.dimensiones import ID_PLAZO_FIJO
from generadores.salud.movimientos import Persona
from generadores.salud.parametros import Parametros
from generadores.salud.plazas import Plaza
from generadores.salud.reglas import UN_DIA, cerrar_mes, listar_cierres, sumar_meses

TABLAS = ("persona", "contrato", "plaza")
# Columnas que ordenan las filas de cada tabla dentro de una carga.
ORDEN = {
    "persona": ("CodigoPersona",),
    "contrato": ("IdContrato", "FechaInicio"),
    "plaza": ("IdPlaza",),
}
REGLAS_BLOQUEANTES = ("R2", "R3", "R4", "R5")
# Claves que no chocan con las reales, para las filas que no corresponden a nadie.
BASE_PERSONA_FANTASMA = 90_000
BASE_CONTRATO_HUERFANO = 90_000
BASE_CONTRATO_TRASLAPADO = 91_000
MOTIVO_FUERA_DE_LISTA = 99

type Fila = dict
type Carga = dict[str, list[Fila]]


@dataclass
class Siembra:
    """Estado de la siembra: las cargas y las filas que ya llevan un error.

    Attributes:
        parametros: los parámetros.
        cargas: cada carga por su fecha.
        tocadas: identidad de las filas ya alteradas.
        bloqueantes: filas de R2 a R5 por carga.
        errores: ``(regla, fecha, tabla, fila)``.
        presentes: personas de cada carga, que ningún error cambia.
    """

    parametros: Parametros
    cargas: dict[date, Carga]
    tocadas: set[int] = field(default_factory=set)
    bloqueantes: dict[date, int] = field(default_factory=lambda: defaultdict(int))
    errores: list[tuple[str, date, str, Fila]] = field(default_factory=list)
    presentes: dict[date, set[str]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Indexa las personas de cada carga."""
        self.presentes = {
            fecha: {fila["CodigoPersona"] for fila in carga["persona"]}
            for fecha, carga in self.cargas.items()
        }

    def listar_fechas(self) -> list[date]:
        """Lista las cargas donde se puede sembrar.

        Returns:
            Las fechas desde el primer mes hasta la última carga con error.
        """
        sector = self.parametros["sector"]
        return listar_cierres(sector["primer_mes"], sector["ultima_carga_con_error"])

    def admite(self, regla: str, fecha: date) -> bool:
        """Indica si una carga admite otra fila de una regla.

        Args:
            regla: código de la regla.
            fecha: la carga.

        Returns:
            Verdadero si no supera el máximo de filas que bloquean.
        """
        maximo = self.parametros["errores"]["maximo_bloqueantes_por_carga"]
        return regla not in REGLAS_BLOQUEANTES or self.bloqueantes[fecha] < maximo

    def anotar(self, regla: str, fecha: date, tabla: str, fila: Fila) -> None:
        """Registra un error sembrado.

        Args:
            regla: código de la regla.
            fecha: la carga.
            tabla: tabla alterada.
            fila: la fila con el error.
        """
        self.tocadas.add(id(fila))
        if regla in REGLAS_BLOQUEANTES:
            self.bloqueantes[fecha] += 1
        self.errores.append((regla, fecha, tabla, fila))


def armar_fila_persona(persona: Persona, fecha: date) -> Fila:
    """Arma la fila de una persona como la ve el origen en una fecha.

    Args:
        persona: la persona.
        fecha: fin de mes de la carga.

    Returns:
        La fila; la salida y el motivo quedan vacíos si todavía no ocurren.
    """
    salio = persona.salida is not None and persona.salida <= fecha
    return {
        "FechaCarga": fecha,
        "CodigoPersona": persona.codigo,
        "IdServicio": persona.servicio,
        "IdGrupo": persona.grupo,
        "FechaIngreso": persona.ingreso,
        "FechaSalida": persona.salida if salio else None,
        "IdMotivo": persona.motivo if salio else None,
    }


def armar_fila_contrato(versiones: list[Contrato], fecha: date) -> Fila:
    """Arma la fila de contrato del origen: la última versión que ya empezó.

    Args:
        versiones: versiones de una persona, en orden de inicio.
        fecha: fin de mes de la carga.

    Returns:
        La fila.
    """
    actual = [v for v in versiones if v.inicio <= fecha][-1]
    return {
        "FechaCarga": fecha,
        "IdContrato": actual.id,
        "CodigoPersona": actual.codigo_persona,
        "IdTipoContrato": actual.tipo,
        "FechaInicio": actual.inicio,
        "FechaVencimiento": actual.vencimiento,
    }


def armar_fila_plaza(numero: int, plaza: Plaza, fecha: date) -> Fila:
    """Arma la fila de una plaza como la ve el origen en una fecha.

    Args:
        numero: clave de la plaza.
        plaza: la plaza.
        fecha: fin de mes de la carga.

    Returns:
        La fila; la cobertura queda vacía si todavía no ocurre.
    """
    cubierta = plaza.cobertura is not None and plaza.cobertura <= fecha
    return {
        "FechaCarga": fecha,
        "IdPlaza": numero,
        "IdServicio": plaza.servicio,
        "IdGrupo": plaza.grupo,
        "FechaApertura": plaza.apertura,
        "FechaCobertura": plaza.cobertura if cubierta else None,
    }


def armar_cargas(
    parametros: Parametros,
    personas: list[Persona],
    contratos: list[Contrato],
    plazas: list[Plaza],
) -> dict[date, Carga]:
    """Arma la foto de apertura y la carga de cada mes, sin errores.

    La foto de apertura solo trae las plazas abiertas; después, el origen conserva las cubiertas.

    Args:
        parametros: los parámetros.
        personas: en el orden de su código.
        contratos: historia de contratos.
        plazas: en el orden de su clave.

    Returns:
        Cada carga por su fecha.
    """
    sector = parametros["sector"]
    versiones: dict[str, list[Contrato]] = defaultdict(list)
    for contrato in contratos:
        versiones[contrato.codigo_persona].append(contrato)
    cargas = {}
    for fecha in [sector["apertura"], *listar_cierres(sector["primer_mes"], sector["corte"])]:
        presentes = [p for p in personas if p.ingreso <= fecha]
        cargas[fecha] = {
            "persona": [armar_fila_persona(p, fecha) for p in presentes],
            "contrato": [armar_fila_contrato(versiones[p.codigo], fecha) for p in presentes],
            "plaza": [
                armar_fila_plaza(numero, plaza, fecha)
                for numero, plaza in enumerate(plazas, start=1)
                if plaza.apertura <= fecha
                and (
                    fecha > sector["apertura"]
                    or plaza.cobertura is None
                    or plaza.cobertura > fecha
                )
            ],
        }
    return cargas


def elegir_fila(
    azar: np.random.Generator,
    siembra: Siembra,
    regla: str,
    tabla: str,
    es_valida: Callable[[date, Fila], bool],
) -> tuple[date, Fila]:
    """Sortea una fila sin errores que cumpla la condición de la regla.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
        regla: código de la regla.
        tabla: tabla donde se busca.
        es_valida: condición sobre la fecha y la fila.

    Returns:
        La fecha de la carga y la fila.
    """
    candidatas = [
        (fecha, fila)
        for fecha in siembra.listar_fechas()
        if siembra.admite(regla, fecha)
        for fila in siembra.cargas[fecha][tabla]
        if id(fila) not in siembra.tocadas and es_valida(fecha, fila)
    ]
    return candidatas[int(azar.integers(len(candidatas)))]


def estaba_antes(siembra: Siembra, fecha: date, codigo: str) -> bool:
    """Indica si una persona estaba en la carga anterior.

    Args:
        siembra: estado de la siembra.
        fecha: la carga.
        codigo: la persona.

    Returns:
        Verdadero si estaba.
    """
    return codigo in siembra.presentes[fecha.replace(day=1) - UN_DIA]


def sembrar_sin_grupo(azar: np.random.Generator, siembra: Siembra) -> None:
    """R2: una persona llega sin grupo en una carga.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
    """
    fecha, fila = elegir_fila(
        azar,
        siembra,
        "R2",
        "persona",
        lambda f, fila: (
            fila["FechaSalida"] is None and estaba_antes(siembra, f, fila["CodigoPersona"])
        ),
    )
    fila["IdGrupo"] = None
    siembra.anotar("R2", fecha, "persona", fila)


def es_salida_del_mes(fecha: date, fila: Fila) -> bool:
    """Indica si una fila lleva una salida ocurrida en el mes de su carga.

    Args:
        fecha: la carga.
        fila: fila de persona.

    Returns:
        Verdadero si la salida es del mes.
    """
    return fila["FechaSalida"] is not None and cerrar_mes(fila["FechaSalida"]) == fecha


def sembrar_salida_anterior(azar: np.random.Generator, siembra: Siembra) -> None:
    """R3: la salida llega antes del ingreso.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
    """
    fecha, fila = elegir_fila(azar, siembra, "R3", "persona", es_salida_del_mes)
    fila["FechaSalida"] = fila["FechaIngreso"] - timedelta(days=int(azar.integers(1, 31)))
    siembra.anotar("R3", fecha, "persona", fila)


def agregar_fila(siembra: Siembra, regla: str, fecha: date, tabla: str, fila: Fila) -> None:
    """Agrega a una carga una fila que no existe en los datos limpios.

    Args:
        siembra: estado de la siembra.
        regla: código de la regla.
        fecha: la carga.
        tabla: tabla.
        fila: la fila nueva.
    """
    siembra.cargas[fecha][tabla].append(fila)
    siembra.anotar(regla, fecha, tabla, fila)


def sembrar_contrato_huerfano(azar: np.random.Generator, siembra: Siembra, orden: int) -> None:
    """R4: llega un contrato de una persona que no está en la planilla.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
        orden: número del error, para su clave.
    """
    fechas = [f for f in siembra.listar_fechas() if siembra.admite("R4", f)]
    fecha = fechas[int(azar.integers(len(fechas)))]
    inicio = fecha.replace(day=int(azar.integers(1, fecha.day + 1)))
    fila = {
        "FechaCarga": fecha,
        "IdContrato": BASE_CONTRATO_HUERFANO + orden,
        "CodigoPersona": f"E{BASE_PERSONA_FANTASMA + orden:05d}",
        "IdTipoContrato": ID_PLAZO_FIJO,
        "FechaInicio": inicio,
        "FechaVencimiento": sumar_meses(inicio, 6) - UN_DIA,
    }
    agregar_fila(siembra, "R4", fecha, "contrato", fila)


def sembrar_traslape(azar: np.random.Generator, siembra: Siembra, orden: int) -> None:
    """R5: llega un segundo contrato que se cruza con el vigente.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
        orden: número del error, para su clave.
    """
    fecha, real = elegir_fila(
        azar,
        siembra,
        "R5",
        "contrato",
        lambda f, fila: (
            fila["FechaInicio"] < f
            and (fila["FechaVencimiento"] is None or fila["FechaVencimiento"] >= f)
        ),
    )
    dias = int(azar.integers(1, (fecha - real["FechaInicio"]).days + 1))
    inicio = real["FechaInicio"] + timedelta(days=dias)
    fila = {
        **real,
        "IdContrato": BASE_CONTRATO_TRASLAPADO + orden,
        "IdTipoContrato": ID_PLAZO_FIJO,
        "FechaInicio": inicio,
        "FechaVencimiento": sumar_meses(inicio, 6) - UN_DIA,
    }
    siembra.tocadas.add(id(real))
    agregar_fila(siembra, "R5", fecha, "contrato", fila)


def sembrar_otro_servicio(azar: np.random.Generator, siembra: Siembra) -> None:
    """R7: una persona llega en otro servicio en una carga.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
    """
    fecha, fila = elegir_fila(
        azar,
        siembra,
        "R7",
        "persona",
        lambda f, fila: (
            fila["FechaSalida"] is None and estaba_antes(siembra, f, fila["CodigoPersona"])
        ),
    )
    servicios = len(siembra.parametros["servicio"])
    salto = int(azar.integers(1, servicios))
    fila["IdServicio"] = (fila["IdServicio"] - 1 + salto) % servicios + 1
    siembra.anotar("R7", fecha, "persona", fila)


def sembrar_motivo_ajeno(azar: np.random.Generator, siembra: Siembra) -> None:
    """R8: una salida llega con un motivo que no está en el catálogo.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
    """
    fecha, fila = elegir_fila(azar, siembra, "R8", "persona", es_salida_del_mes)
    fila["IdMotivo"] = MOTIVO_FUERA_DE_LISTA
    siembra.anotar("R8", fecha, "persona", fila)


def sembrar_repetidas(azar: np.random.Generator, siembra: Siembra, cantidad: int) -> None:
    """R1: llegan filas copiadas tal cual.

    Args:
        azar: flujo de la regla.
        siembra: estado de la siembra.
        cantidad: copias.
    """
    for _ in range(cantidad):
        tabla = TABLAS[int(azar.integers(len(TABLAS)))]
        fecha, original = elegir_fila(azar, siembra, "R1", tabla, lambda _f, _fila: True)
        siembra.tocadas.add(id(original))
        agregar_fila(siembra, "R1", fecha, tabla, dict(original))


def numerar_filas(cargas: dict[date, Carga]) -> None:
    """Ordena las filas de cada carga y les pone su número de fila.

    Args:
        cargas: cada carga por su fecha.
    """
    for carga in cargas.values():
        for tabla in TABLAS:
            carga[tabla].sort(key=lambda fila: [fila[columna] for columna in ORDEN[tabla]])
            for numero, fila in enumerate(carga[tabla], start=1):
                fila["NumeroFila"] = numero


def sembrar_errores(
    parametros: Parametros, semilla: int, cargas: dict[date, Carga]
) -> list[tuple[str, date, str, Fila]]:
    """Siembra los errores de la sección 9 y numera las filas.

    Args:
        parametros: los parámetros.
        semilla: semilla del sector.
        cargas: cargas limpias; se alteran aquí.

    Returns:
        ``(regla, fecha, tabla, fila)`` de cada error.
    """
    siembra = Siembra(parametros, cargas)
    cantidades = parametros["errores"]
    azar = {
        regla: crear_azar(semilla, f"salud.errores.{regla}")
        for regla in ("r1", "r2", "r3", "r4", "r5", "r7", "r8")
    }
    for _ in range(cantidades["r2"]):
        sembrar_sin_grupo(azar["r2"], siembra)
    for _ in range(cantidades["r3"]):
        sembrar_salida_anterior(azar["r3"], siembra)
    for orden in range(cantidades["r4"]):
        sembrar_contrato_huerfano(azar["r4"], siembra, orden)
    for orden in range(cantidades["r5"]):
        sembrar_traslape(azar["r5"], siembra, orden)
    for _ in range(cantidades["r7"]):
        sembrar_otro_servicio(azar["r7"], siembra)
    for _ in range(cantidades["r8"]):
        sembrar_motivo_ajeno(azar["r8"], siembra)
    sembrar_repetidas(azar["r1"], siembra, cantidades["r1"])
    numerar_filas(cargas)
    return siembra.errores
