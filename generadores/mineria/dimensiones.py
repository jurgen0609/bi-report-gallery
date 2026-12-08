"""Construye las dimensiones de la mina y el plan horario.

Entradas  : los parámetros de la simulación.
Salidas   : las tablas turno (27), hora (12), equipo (28), categoria (jerarquía de GMG), causa,
            destino y regla, y plan_hora, con una fila por turno, hora y pala.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import pyarrow as pa

from generadores.mineria.parametros import (
    MINUTOS_POR_DIA,
    MINUTOS_POR_HORA,
    Parametros,
    leer_minuto_reloj,
)

PALA, CAMION = "Pala", "Camión"
TURNO_A, TURNO_B = "A", "B"

# Causas de tiempo; las cuatro primeras son las fases del ciclo.
CARGA = "Carga"
ACARREO = "Acarreo"
DESCARGA = "Descarga"
RETORNO = "Retorno"
CAMBIO_FRENTE = "Cambio de frente"
LIMPIEZA_FRENTE = "Limpieza de frente"
COLA_PALA = "Cola en pala"
COLA_DESTINO = "Cola en destino"
ESPERA_CAMION = "Espera de camión"
VOLADURA = "Voladura"
INSPECCION = "Inspección de inicio de turno"
SIN_CAUSA = "Detenido sin causa"
REFRIGERIO = "Refrigerio"
SIN_OPERADOR = "Sin operador"
TORMENTA = "Tormenta eléctrica"
MANTENIMIENTO = "Mantenimiento programado"
FALLA = "Falla"

# Categoría y categoría que la contiene, según la tabla 1 de la guía de GMG (2020).
CATEGORIAS = (
    ("Calendario", None),
    ("Programado", "Calendario"),
    ("Disponible", "Programado"),
    ("Operativo", "Disponible"),
    ("Trabajo", "Operativo"),
    ("Productivo", "Trabajo"),
    ("No Productivo", "Trabajo"),
    ("Demora Operativa", "Operativo"),
    ("En Espera", "Disponible"),
    ("Espera Operativa", "En Espera"),
    ("Espera Externa", "En Espera"),
    ("Fuera de Servicio", "Programado"),
    ("No Programado", "Calendario"),
)
CAUSAS = (
    (CARGA, "Productivo"),
    (ACARREO, "Productivo"),
    (DESCARGA, "Productivo"),
    (RETORNO, "Productivo"),
    (CAMBIO_FRENTE, "No Productivo"),
    (LIMPIEZA_FRENTE, "No Productivo"),
    (COLA_PALA, "Demora Operativa"),
    (COLA_DESTINO, "Demora Operativa"),
    (ESPERA_CAMION, "Demora Operativa"),
    (VOLADURA, "Demora Operativa"),
    (INSPECCION, "Demora Operativa"),
    (SIN_CAUSA, "Demora Operativa"),
    (REFRIGERIO, "Espera Operativa"),
    (SIN_OPERADOR, "Espera Operativa"),
    (TORMENTA, "Espera Externa"),
    (MANTENIMIENTO, "Fuera de Servicio"),
    (FALLA, "Fuera de Servicio"),
)
ID_CATEGORIA = {nombre: posicion for posicion, (nombre, _) in enumerate(CATEGORIAS, start=1)}
ID_CAUSA = {nombre: posicion for posicion, (nombre, _) in enumerate(CAUSAS, start=1)}


@dataclass(frozen=True)
class Turno:
    """Un turno de 12 horas.

    Attributes:
        id: posición del turno en el período, desde 1.
        fecha: día en que empieza.
        letra: ``A`` de día o ``B`` de noche.
        inicio: fecha y hora en que empieza.
        es_referencia: el turno que el reporte abre y que sigue el guion.
    """

    id: int
    fecha: date
    letra: str
    inicio: datetime
    es_referencia: bool


@dataclass(frozen=True)
class Equipo:
    """Una pala o un camión.

    Attributes:
        id: clave en ``dim_equipo``.
        codigo: como ``P-01`` o ``C-14``.
        tipo: ``Pala`` o ``Camión``.
        material: ``Mineral`` o ``Desmonte``.
    """

    id: int
    codigo: str
    tipo: str
    material: str


def listar_turnos(parametros: Parametros) -> list[Turno]:
    """Lista los turnos del período; el último día solo tiene turno A.

    Args:
        parametros: los parámetros.

    Returns:
        Los turnos en orden.
    """
    sector = parametros["sector"]
    turnos: list[Turno] = []
    dia = sector["primer_dia"]
    while dia <= sector["ultimo_dia"]:
        es_ultimo = dia == sector["ultimo_dia"]
        letras = (TURNO_A,) if es_ultimo else (TURNO_A, TURNO_B)
        for letra in letras:
            minuto = leer_minuto_reloj(sector[f"inicio_turno_{letra.lower()}"])
            inicio = datetime.combine(dia, time()) + timedelta(minutes=minuto)
            turnos.append(Turno(len(turnos) + 1, dia, letra, inicio, es_ultimo))
        dia += timedelta(days=1)
    return turnos


def listar_equipos(parametros: Parametros) -> list[Equipo]:
    """Lista las palas y después los camiones.

    Args:
        parametros: los parámetros.

    Returns:
        Los equipos en el orden de su clave.
    """
    equipos = [
        Equipo(posicion, pala["codigo"], PALA, pala["material"])
        for posicion, pala in enumerate(parametros["pala"], start=1)
    ]
    flota = parametros["flota"]
    for numero in range(1, flota["camiones"] + 1):
        material = "Mineral" if numero <= flota["ultimo_camion_mineral"] else "Desmonte"
        equipos.append(Equipo(len(equipos) + 1, f"C-{numero:02d}", CAMION, material))
    return equipos


def construir_turnos(turnos: list[Turno]) -> pa.Table:
    """Arma la dimensión de turnos.

    Args:
        turnos: los turnos.

    Returns:
        Una fila por turno.
    """
    duracion = timedelta(hours=12)
    return pa.table(
        {
            "IdTurno": pa.array([t.id for t in turnos], pa.int8()),
            "Fecha": pa.array([t.fecha for t in turnos], pa.date32()),
            "Letra": pa.array([t.letra for t in turnos]),
            "NombreTurno": pa.array([f"{t.fecha:%d/%m} {t.letra}" for t in turnos]),
            "FechaHoraInicio": pa.array([t.inicio for t in turnos], pa.timestamp("ms")),
            "FechaHoraFin": pa.array([t.inicio + duracion for t in turnos], pa.timestamp("ms")),
            "EsReferencia": pa.array([t.es_referencia for t in turnos], pa.bool_()),
        }
    )


def construir_horas(parametros: Parametros) -> pa.Table:
    """Arma las horas del turno con sus etiquetas de reloj; cada hora es también un corte.

    Args:
        parametros: los parámetros.

    Returns:
        Una fila por hora del turno.
    """
    sector = parametros["sector"]
    horas = range(1, sector["minutos_turno"] // MINUTOS_POR_HORA + 1)

    def rotular(inicio: str, desplazamiento: int) -> str:
        minuto = (leer_minuto_reloj(inicio) + desplazamiento * MINUTOS_POR_HORA) % MINUTOS_POR_DIA
        return f"{minuto // MINUTOS_POR_HORA:02d}:{minuto % MINUTOS_POR_HORA:02d}"

    columnas = {"IdHora": pa.array(horas, pa.int8())}
    for letra in (TURNO_A, TURNO_B):
        inicio = sector[f"inicio_turno_{letra.lower()}"]
        columnas[f"HoraTurno{letra}"] = pa.array([rotular(inicio, h - 1) for h in horas])
        columnas[f"CorteTurno{letra}"] = pa.array([rotular(inicio, h) for h in horas])
    return pa.table(columnas)


def construir_equipos(parametros: Parametros) -> pa.Table:
    """Arma la dimensión de equipos; la capacidad nominal solo está definida para los camiones.

    Args:
        parametros: los parámetros.

    Returns:
        Una fila por equipo.
    """
    equipos = listar_equipos(parametros)
    nominal = parametros["flota"]["carga_util_nominal_t"]
    return pa.table(
        {
            "IdEquipo": pa.array([e.id for e in equipos], pa.int8()),
            "CodigoEquipo": pa.array([e.codigo for e in equipos]),
            "Tipo": pa.array([e.tipo for e in equipos]),
            "Material": pa.array([e.material for e in equipos]),
            "CapacidadNominalT": pa.array(
                [nominal if e.tipo == CAMION else None for e in equipos], pa.int16()
            ),
        }
    )


def listar_ancestros(categoria: str) -> set[str]:
    """Devuelve una categoría y las que la contienen.

    Args:
        categoria: nombre de la categoría.

    Returns:
        Los nombres.
    """
    padres = dict(CATEGORIAS)
    nombres = set()
    actual: str | None = categoria
    while actual is not None:
        nombres.add(actual)
        actual = padres[actual]
    return nombres


def construir_categorias() -> pa.Table:
    """Arma la jerarquía de GMG con las marcas que usan K6 a K8.

    Returns:
        Una fila por categoría; ``EsDisponible`` es verdadero en Disponible y en lo que contiene,
        igual que las demás marcas.
    """
    ancestros = [listar_ancestros(nombre) for nombre, _ in CATEGORIAS]
    columnas = {
        "IdCategoria": pa.array(range(1, len(CATEGORIAS) + 1), pa.int8()),
        "NombreCategoria": pa.array([nombre for nombre, _ in CATEGORIAS]),
        "IdCategoriaPadre": pa.array(
            [ID_CATEGORIA.get(padre) for _, padre in CATEGORIAS], pa.int8()
        ),
        "Nivel": pa.array([len(nombres) for nombres in ancestros], pa.int8()),
    }
    for marca in ("Programado", "Disponible", "Operativo", "Trabajo"):
        columnas[f"Es{marca}"] = pa.array([marca in nombres for nombres in ancestros], pa.bool_())
    return pa.table(columnas)


def construir_causas() -> pa.Table:
    """Arma la dimensión de causas de tiempo.

    Returns:
        Una fila por causa.
    """
    return pa.table(
        {
            "IdCausa": pa.array(range(1, len(CAUSAS) + 1), pa.int8()),
            "NombreCausa": pa.array([nombre for nombre, _ in CAUSAS]),
            "IdCategoria": pa.array(
                [ID_CATEGORIA[categoria] for _, categoria in CAUSAS], pa.int8()
            ),
        }
    )


def construir_destinos(parametros: Parametros) -> pa.Table:
    """Arma la dimensión de destinos con el acarreo estándar de su rampa.

    Args:
        parametros: los parámetros.

    Returns:
        Una fila por destino.
    """
    destinos = parametros["destino"]
    estandar = f"{parametros['ciclo']['acarreo_estandar']:.1f}"
    return pa.table(
        {
            "IdDestino": pa.array(range(1, len(destinos) + 1), pa.int8()),
            "NombreDestino": pa.array([d["nombre"] for d in destinos]),
            "Rampa": pa.array([d["rampa"] for d in destinos]),
            "AcarreoEstandarMinutos": pa.array([estandar] * len(destinos)).cast(
                pa.decimal128(4, 1)
            ),
        }
    )


def construir_reglas(parametros: Parametros) -> pa.Table:
    """Arma la dimensión de reglas de la lista de acción; un umbral que no aplica queda vacío.

    Args:
        parametros: los parámetros.

    Returns:
        Una fila por regla.
    """
    reglas = parametros["regla"]
    columnas = {
        "IdRegla": pa.array(range(1, len(reglas) + 1), pa.int8()),
        "CodigoRegla": pa.array([r["codigo"] for r in reglas]),
        "Prioridad": pa.array([r["prioridad"] for r in reglas], pa.int8()),
        "Forma": pa.array([r["forma"] for r in reglas]),
        "Condicion": pa.array([r["condicion"] for r in reglas]),
        "Accion": pa.array([r["accion"] for r in reglas]),
    }
    for umbral in ("Minutos", "Camiones", "Porcentaje"):
        valores = [r.get(f"umbral_{umbral.lower()}") for r in reglas]
        columnas[f"Umbral{umbral}"] = pa.array(valores, pa.int16())
    return pa.table(columnas)


def construir_plan(parametros: Parametros, turnos: list[Turno]) -> pa.Table:
    """Arma el plan horario, igual en cada turno y repartido en partes iguales entre las palas.

    Args:
        parametros: los parámetros.
        turnos: los turnos.

    Returns:
        Una fila por turno, hora y pala.

    Raises:
        ValueError: si el plan de una hora no se reparte en toneladas enteras.
    """
    palas = [e for e in listar_equipos(parametros) if e.tipo == PALA]
    por_hora = parametros["plan"]["toneladas_por_hora"]
    sin_reparto = [toneladas for toneladas in por_hora if toneladas % len(palas)]
    if sin_reparto:
        raise ValueError(f"Plan inválido en toneladas_por_hora: {sin_reparto}")
    filas = [
        (turno.id, hora, pala.id, toneladas // len(palas))
        for turno in turnos
        for hora, toneladas in enumerate(por_hora, start=1)
        for pala in palas
    ]
    columnas = list(zip(*filas, strict=True))
    return pa.table(
        {
            "IdTurno": pa.array(columnas[0], pa.int8()),
            "IdHora": pa.array(columnas[1], pa.int8()),
            "IdPala": pa.array(columnas[2], pa.int8()),
            "Toneladas": pa.array(columnas[3], pa.int32()),
        }
    )


def construir_dimensiones(parametros: Parametros, turnos: list[Turno]) -> dict[str, pa.Table]:
    """Arma las siete dimensiones.

    Args:
        parametros: los parámetros.
        turnos: los turnos.

    Returns:
        Cada tabla por su nombre.
    """
    return {
        "turno": construir_turnos(turnos),
        "hora": construir_horas(parametros),
        "equipo": construir_equipos(parametros),
        "categoria": construir_categorias(),
        "causa": construir_causas(),
        "destino": construir_destinos(parametros),
        "regla": construir_reglas(parametros),
    }
