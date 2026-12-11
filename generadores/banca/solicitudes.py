"""Genera las solicitudes de crédito de Comercial a partir de los desembolsos.

Entradas  : la calibración (bloque ``[solicitud]``), el hecho desembolso y la semilla, con un flujo
            aleatorio propio por producto.
Salidas   : la tabla solicitud, una fila por solicitud con su estado al corte, y la tabla
            parametro_solicitud, una fila por producto con los supuestos del embudo.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc

from generadores.banca.calibracion import MES_CORTE, Calibracion
from generadores.banca.desembolsos import SOLES_POR_UNIDAD, sortear_lognormal
from generadores.banca.dimensiones import listar_dias_habiles
from generadores.comun.azar import crear_azar
from generadores.comun.salida import armar_decimal, leer_unidades

DIGITOS_CODIGO = 7
PRIMER_ANIO = 2025
# El código de cada estado es su posición.
ESTADOS = (
    "Desembolsada",
    "Aprobada sin desembolso",
    "Aprobada por desembolsar al corte",
    "Rechazada",
    "Desistida en evaluación",
    "En evaluación al corte",
)
DESEMBOLSADA, SIN_DESEMBOLSO, POR_DESEMBOLSAR, RECHAZADA, DESISTIDA, EN_EVALUACION = range(6)
ESTADOS_CON_DECISION = (DESEMBOLSADA, SIN_DESEMBOLSO, POR_DESEMBOLSAR, RECHAZADA)
SIN_FECHA = -1
SIN_OPERACION = 0

type Columnas = dict[str, np.ndarray]


@dataclass(frozen=True)
class DiasHabiles:
    """Los días hábiles del calendario; las fechas del embudo se manejan como su posición.

    Attributes:
        claves: ``AAAAMMDD`` de cada día hábil, en orden.
        corte: posición del último día hábil del mes de corte.
        inicio_2026: posición del primer día hábil de 2026.
        corte_mes: posiciones de los días hábiles del mes de corte.
    """

    claves: np.ndarray
    corte: int
    inicio_2026: int
    corte_mes: np.ndarray


def construir_dias_habiles(calibracion: Calibracion) -> DiasHabiles:
    """Arma el eje de días hábiles.

    Args:
        calibracion: la calibración, con los feriados.

    Returns:
        El eje, con las marcas de corte y de 2026.
    """
    por_mes = listar_dias_habiles(calibracion)
    claves = np.array([clave for mes in por_mes for clave in mes])
    corte_mes = np.flatnonzero(np.isin(claves, por_mes[MES_CORTE]))
    return DiasHabiles(
        claves=claves,
        corte=int(corte_mes[-1]),
        inicio_2026=int(np.searchsorted(claves, 20260101)),
        corte_mes=corte_mes,
    )


def convertir_respuesta(
    parametros: Mapping, es_2026: np.ndarray, u_estandar: np.ndarray, u_dias: np.ndarray
) -> np.ndarray:
    """Convierte dos uniformes en los días hábiles de respuesta.

    Con los mismos uniformes, la respuesta de 2025 y la de 2026 solo difieren en si cae dentro
    del estándar.

    Args:
        parametros: supuestos del producto.
        es_2026: por solicitud, si rigen las tasas de 2026.
        u_estandar: uniforme que decide si cae dentro del estándar.
        u_dias: uniforme que ubica el día dentro de su tramo.

    Returns:
        Los días hábiles de respuesta de cada solicitud.
    """
    minimo, maximo = parametros["respuesta"]
    estandar = parametros["estandar"]
    dentro_2025, dentro_2026 = parametros["dentro_estandar"]
    dentro = u_estandar * 100 < np.where(es_2026, dentro_2026, dentro_2025)
    desde = np.where(dentro, minimo, estandar + 1)
    ancho = np.where(dentro, estandar - minimo + 1, maximo - estandar)
    return desde + (u_dias * ancho).astype(np.int64)


def sortear_respuesta(
    azar: np.random.Generator, parametros: Mapping, es_2026: np.ndarray
) -> np.ndarray:
    """Sortea la respuesta de solicitudes que ya tienen fecha de ingreso.

    Args:
        azar: el generador del producto.
        parametros: supuestos del producto.
        es_2026: por solicitud, si ingresa desde 2026.

    Returns:
        Los días hábiles de respuesta.
    """
    u_estandar, u_dias = azar.random((2, len(es_2026)))
    return convertir_respuesta(parametros, es_2026, u_estandar, u_dias)


def sortear_hacia_atras(
    azar: np.random.Generator, parametros: Mapping, inicio_2026: int, desembolso: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Sortea el plazo de desembolso y la respuesta de operaciones, sin mirar el arranque.

    El año del ingreso depende de la respuesta: rige 2026 si con sus tasas el ingreso cae en 2026;
    si no, rige 2025.

    Args:
        azar: el generador del producto.
        parametros: supuestos del producto.
        inicio_2026: posición del primer día hábil de 2026.
        desembolso: posición del día de desembolso de cada operación.

    Returns:
        Los días hábiles de la aprobación al desembolso y los de respuesta.
    """
    minimo, maximo = parametros["desembolso"]
    plazo = azar.integers(minimo, maximo + 1, len(desembolso))
    u_estandar, u_dias = azar.random((2, len(desembolso)))
    todas = np.ones(len(desembolso), dtype=bool)
    respuesta_2026 = convertir_respuesta(parametros, todas, u_estandar, u_dias)
    es_2026 = desembolso - plazo - respuesta_2026 >= inicio_2026
    return plazo, convertir_respuesta(parametros, es_2026, u_estandar, u_dias)


def sortear_plazos(
    azar: np.random.Generator, parametros: Mapping, inicio_2026: int, desembolso: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Sortea los plazos hacia atrás desde cada desembolso, condicionados a caber.

    Ningún ingreso cae antes del primer día hábil del calendario: las operaciones que no caben
    repiten el sorteo hasta caber (D18).

    Args:
        azar: el generador del producto.
        parametros: supuestos del producto.
        inicio_2026: posición del primer día hábil de 2026.
        desembolso: posición del día de desembolso de cada operación.

    Returns:
        Los días hábiles de la aprobación al desembolso y los de respuesta.

    Raises:
        ValueError: si una operación no cabe ni con los plazos mínimos.
    """
    minimo = parametros["desembolso"][0] + parametros["respuesta"][0]
    if desembolso.size and desembolso.min() < minimo:
        raise ValueError(
            f"Plazos inválidos en {parametros['nombre']}: una operación no cabe en el calendario"
        )
    plazo, respuesta = sortear_hacia_atras(azar, parametros, inicio_2026, desembolso)
    fuera = np.flatnonzero(desembolso < plazo + respuesta)
    while fuera.size:
        plazo[fuera], respuesta[fuera] = sortear_hacia_atras(
            azar, parametros, inicio_2026, desembolso[fuera]
        )
        fuera = fuera[desembolso[fuera] < plazo[fuera] + respuesta[fuera]]
    return plazo, respuesta


def construir_desembolsadas(
    operaciones: Columnas, parametros: Mapping, dias: DiasHabiles, azar: np.random.Generator
) -> Columnas:
    """Crea la solicitud de cada operación desembolsada.

    Args:
        operaciones: las operaciones del producto.
        parametros: supuestos del producto.
        dias: el eje de días hábiles.
        azar: el generador del producto.

    Returns:
        Una solicitud por operación, con su monto y su enlace.
    """
    desembolso = operaciones["Posicion"]
    plazo, respuesta = sortear_plazos(azar, parametros, dias.inicio_2026, desembolso)
    decision = desembolso - plazo
    return {
        "IdAgencia": operaciones["IdAgencia"],
        "IdEjecutivo": operaciones["IdEjecutivo"],
        "IdSegmento": operaciones["IdSegmento"],
        "Ingreso": decision - respuesta,
        "Decision": decision,
        "Desembolso": desembolso,
        "Estado": np.full(len(desembolso), DESEMBOLSADA),
        "Monto": operaciones["Monto"],
        "IdDesembolso": operaciones["IdDesembolso"],
    }


def construir_cola(
    operaciones: Columnas, parametros: Mapping, dias: DiasHabiles, azar: np.random.Generator
) -> Columnas:
    """Crea las solicitudes que se habrían desembolsado después del corte.

    Cada día hábil posterior al corte repite un día del mes de corte, con sus operaciones, hasta
    el plazo máximo del producto. Quedan las que ingresaron hasta el corte.

    Args:
        operaciones: las operaciones del producto.
        parametros: supuestos del producto.
        dias: el eje de días hábiles.
        azar: el generador del producto.

    Returns:
        Las solicitudes pendientes, sin monto ni operación.
    """
    del_mes = [np.flatnonzero(operaciones["Posicion"] == dia) for dia in dias.corte_mes]
    horizonte = parametros["desembolso"][1] + parametros["respuesta"][1]
    filas = [del_mes[paso % len(del_mes)] for paso in range(horizonte)]
    origen = np.concatenate(filas)
    desembolso = np.repeat(
        np.arange(dias.corte + 1, dias.corte + 1 + horizonte), [len(parte) for parte in filas]
    )
    plazo, respuesta = sortear_plazos(azar, parametros, dias.inicio_2026, desembolso)
    decision = desembolso - plazo
    ingreso = decision - respuesta
    entra = ingreso <= dias.corte
    return {
        "IdAgencia": operaciones["IdAgencia"][origen][entra],
        "IdEjecutivo": operaciones["IdEjecutivo"][origen][entra],
        "IdSegmento": operaciones["IdSegmento"][origen][entra],
        "Ingreso": ingreso[entra],
        "Decision": decision[entra],
        "Desembolso": desembolso[entra],
        "Estado": np.where(decision[entra] <= dias.corte, POR_DESEMBOLSAR, EN_EVALUACION),
        "Monto": np.zeros(int(entra.sum()), dtype=np.int64),
        "IdDesembolso": np.full(int(entra.sum()), SIN_OPERACION),
    }


def contar_acompanantes(convertidas: int, parametros: Mapping, anio: int) -> dict[int, int]:
    """Fija cuántas solicitudes acompañan a las que convierten en una cohorte.

    Args:
        convertidas: solicitudes desembolsadas, o por desembolsar, de la cohorte.
        parametros: supuestos del producto.
        anio: año de las tasas.

    Returns:
        La cantidad de aprobadas sin desembolso, rechazadas y desistidas, por estado.
    """
    aprobacion = parametros["aprobacion"][anio - PRIMER_ANIO] / 100
    conversion = parametros["conversion"] / 100
    desistidas = parametros["desistidas"] / 100
    sin_desembolso = round(convertidas * (1 - conversion) / conversion)
    aprobadas = convertidas + sin_desembolso
    rechazadas = round(aprobadas * (1 - aprobacion) / aprobacion)
    return {
        SIN_DESEMBOLSO: sin_desembolso,
        RECHAZADA: rechazadas,
        DESISTIDA: round((aprobadas + rechazadas) * desistidas / (1 - desistidas)),
    }


def construir_acompanantes(
    convertidas: Columnas, parametros: Mapping, dias: DiasHabiles, azar: np.random.Generator
) -> Columnas:
    """Crea las solicitudes que no llegan a desembolso, por cohorte de mes de ingreso.

    Cada una copia ejecutivo, agencia, segmento y día de ingreso de una convertida de su mes,
    elegida al azar con reposición: el peso de cada ejecutivo y día es el de sus convertidas.

    Args:
        convertidas: las desembolsadas del producto y las de la cola.
        parametros: supuestos del producto.
        dias: el eje de días hábiles.
        azar: el generador del producto.

    Returns:
        Las solicitudes con su estado al corte, sin monto ni operación.
    """
    mes = dias.claves[convertidas["Ingreso"]] // 100
    orden = np.argsort(mes, kind="stable")
    meses, inicios = np.unique(mes[orden], return_index=True)
    origenes, estados = [], []
    for clave, grupo in zip(meses, np.split(orden, inicios[1:]), strict=True):
        # La cohorte de diciembre de 2024 usa las tasas de 2025 (D19).
        anio = max(int(clave) // 100, PRIMER_ANIO)
        for estado, cantidad in contar_acompanantes(len(grupo), parametros, anio).items():
            origenes.append(grupo[azar.integers(0, len(grupo), cantidad)])
            estados.append(np.full(cantidad, estado))
    origen = np.concatenate(origenes)
    previsto = np.concatenate(estados)
    ingreso = convertidas["Ingreso"][origen]
    decision = ingreso + sortear_respuesta(azar, parametros, ingreso >= dias.inicio_2026)
    minimo, maximo = parametros["desembolso"]
    desembolso = decision + azar.integers(minimo, maximo + 1, len(origen))
    # Una fecha posterior al corte todavía no ocurre (D20).
    estado = np.where(
        (previsto == SIN_DESEMBOLSO) & (desembolso > dias.corte), POR_DESEMBOLSAR, previsto
    )
    estado = np.where(decision > dias.corte, EN_EVALUACION, estado)
    return {
        "IdAgencia": convertidas["IdAgencia"][origen],
        "IdEjecutivo": convertidas["IdEjecutivo"][origen],
        "IdSegmento": convertidas["IdSegmento"][origen],
        "Ingreso": ingreso,
        "Decision": decision,
        "Desembolso": desembolso,
        "Estado": estado,
        "Monto": np.zeros(len(origen), dtype=np.int64),
        "IdDesembolso": np.full(len(origen), SIN_OPERACION),
    }


def unir(partes: list[Columnas]) -> Columnas:
    """Concatena grupos de columnas con los mismos nombres.

    Args:
        partes: los grupos.

    Returns:
        Un arreglo por columna.
    """
    return {nombre: np.concatenate([p[nombre] for p in partes]) for nombre in partes[0]}


def generar_producto(
    operaciones: Columnas, calibracion: Calibracion, producto: int, dias: DiasHabiles, semilla: int
) -> Columnas:
    """Genera el embudo completo de un producto.

    Args:
        operaciones: las operaciones del producto.
        calibracion: la calibración.
        producto: posición del producto.
        dias: el eje de días hábiles.
        semilla: semilla del sector.

    Returns:
        Todas sus solicitudes, con el monto de las no desembolsadas sorteado.
    """
    parametros = calibracion.datos["solicitud"]["producto"][producto]
    azar = crear_azar(semilla, f"solicitud.{producto}")
    desembolsadas = construir_desembolsadas(operaciones, parametros, dias, azar)
    cola = construir_cola(operaciones, parametros, dias, azar)
    convertidas = unir([desembolsadas, cola])
    acompanantes = construir_acompanantes(convertidas, parametros, dias, azar)
    filas = unir([convertidas, acompanantes])
    sin_operacion = np.flatnonzero(filas["IdDesembolso"] == SIN_OPERACION)
    montos = sortear_lognormal(azar, calibracion.productos[producto], "ticket", len(sin_operacion))
    filas["Monto"][sin_operacion] = np.rint(montos / SOLES_POR_UNIDAD).astype(np.int64)
    filas["IdProducto"] = np.full(len(filas["Estado"]), producto + 1)
    return filas


def leer_operaciones(desembolso: pa.Table, dias: DiasHabiles) -> Columnas:
    """Lee las columnas del hecho desembolso que el embudo necesita.

    Args:
        desembolso: el hecho desembolso.
        dias: el eje de días hábiles.

    Returns:
        Las columnas, con la fecha como posición y el monto en unidades de 100 soles.
    """
    nombres = ("IdDesembolso", "IdAgencia", "IdEjecutivo", "IdProducto", "IdSegmento")
    columnas = {nombre: desembolso[nombre].to_numpy().astype(np.int64) for nombre in nombres}
    columnas["Posicion"] = np.searchsorted(dias.claves, desembolso["IdFecha"].to_numpy())
    columnas["Monto"] = leer_unidades(desembolso["Monto"])
    return columnas


def armar_tabla(filas: Columnas, dias: DiasHabiles) -> pa.Table:
    """Da su tipo a las columnas y numera las solicitudes por fecha de ingreso.

    Args:
        filas: las solicitudes de todos los productos.
        dias: el eje de días hábiles.

    Returns:
        La tabla solicitud.
    """
    orden = np.argsort(filas["Ingreso"], kind="stable")
    filas = {nombre: valores[orden] for nombre, valores in filas.items()}
    estado = filas["Estado"]
    sin_decision = ~np.isin(estado, ESTADOS_CON_DECISION)
    sin_desembolso = estado != DESEMBOLSADA
    ids = pa.array(np.arange(1, len(estado) + 1), pa.int32())
    codigos = pc.binary_join_element_wise(
        "SOL", pc.utf8_lpad(ids.cast(pa.string()), DIGITOS_CODIGO, "0"), ""
    )

    def fechas(posiciones: np.ndarray, vacias: np.ndarray) -> pa.Array:
        return pa.array(dias.claves[posiciones], pa.int32(), mask=vacias)

    return pa.table(
        {
            "IdSolicitud": ids,
            "CodigoSolicitud": codigos,
            "IdAgencia": pa.array(filas["IdAgencia"], pa.int16()),
            "IdEjecutivo": pa.array(filas["IdEjecutivo"], pa.int16()),
            "IdProducto": pa.array(filas["IdProducto"], pa.int8()),
            "IdSegmento": pa.array(filas["IdSegmento"], pa.int8()),
            "IdFechaIngreso": fechas(filas["Ingreso"], np.zeros(len(estado), dtype=bool)),
            "IdFechaDecision": fechas(filas["Decision"], sin_decision),
            "IdFechaDesembolso": fechas(filas["Desembolso"], sin_desembolso),
            "IdDesembolso": pa.array(filas["IdDesembolso"], pa.int32(), mask=sin_desembolso),
            "Estado": pc.take(pa.array(ESTADOS), pa.array(estado)),
            "MontoSolicitado": armar_decimal(filas["Monto"], 18, 4),
            "DiasRespuesta": pa.array(
                filas["Decision"] - filas["Ingreso"], pa.int16(), mask=sin_decision
            ),
        }
    )


def construir_solicitudes(
    calibracion: Calibracion, desembolso: pa.Table, semilla: int
) -> pa.Table:
    """Arma el hecho de solicitudes sin tocar los desembolsos.

    Args:
        calibracion: la calibración.
        desembolso: el hecho desembolso ya generado.
        semilla: semilla del sector.

    Returns:
        La tabla solicitud, una fila por solicitud con su estado al corte.
    """
    dias = construir_dias_habiles(calibracion)
    operaciones = leer_operaciones(desembolso, dias)
    partes = []
    for producto in range(len(calibracion.productos)):
        propias = operaciones["IdProducto"] == producto + 1
        del_producto = {nombre: valores[propias] for nombre, valores in operaciones.items()}
        partes.append(generar_producto(del_producto, calibracion, producto, dias, semilla))
    return armar_tabla(unir(partes), dias)


def construir_parametros(calibracion: Calibracion) -> pa.Table:
    """Arma la tabla de supuestos del embudo con la que dbt prueba rangos y estándares.

    Args:
        calibracion: la calibración.

    Returns:
        Una fila por producto.
    """
    productos = calibracion.datos["solicitud"]["producto"]
    columnas = {
        "AprobacionPct2025": ("aprobacion", 0),
        "AprobacionPct2026": ("aprobacion", 1),
        "DesistidasPct": ("desistidas", None),
        "ConversionPct": ("conversion", None),
        "RespuestaMinimaDias": ("respuesta", 0),
        "RespuestaMaximaDias": ("respuesta", 1),
        "EstandarDias": ("estandar", None),
        "DentroEstandarPct2025": ("dentro_estandar", 0),
        "DentroEstandarPct2026": ("dentro_estandar", 1),
        "DesembolsoMinimoDias": ("desembolso", 0),
        "DesembolsoMaximoDias": ("desembolso", 1),
    }
    datos = {"IdProducto": pa.array(range(1, len(productos) + 1), pa.int8())}
    for columna, (clave, posicion) in columnas.items():
        valores = [p[clave] if posicion is None else p[clave][posicion] for p in productos]
        datos[columna] = pa.array(valores, pa.int16())
    return pa.table(datos)
