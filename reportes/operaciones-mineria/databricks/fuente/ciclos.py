"""Arma los ciclos de cada camión a partir de sus intervalos.

Entradas  : los intervalos de ``estados.armar_intervalos`` y los catálogos ``turno``, ``equipo`` y
            ``ruta``.
Salidas   : la tabla ``ciclo``, una fila por periodo con la tolva llena (spec, sección 11).
Ejecución : solo define funciones de PySpark; las usan el pipeline de Databricks y las pruebas.
"""

from estados import (
    ACARREO,
    CAMION,
    CARGA,
    COLA_DESTINO,
    COLA_PALA,
    DESCARGA,
    RETORNO,
    SEGUNDOS_POR_HORA,
    TOLVA_LLENA_T,
    a_minutos,
    fechar,
)
from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F  # noqa: N812

POR_CAMION = ["IdTurno", "CodigoEquipo"]
POR_PERIODO = [*POR_CAMION, "Periodo"]
CAUSAS_DEL_CICLO = {
    "ColaPala": COLA_PALA,
    "Carga": CARGA,
    "Acarreo": ACARREO,
    "ColaDestino": COLA_DESTINO,
    "Descarga": DESCARGA,
    "Retorno": RETORNO,
}


def numerar_periodos(intervalos: DataFrame) -> DataFrame:
    """Numera los periodos seguidos con la tolva llena o vacía de cada camión."""
    en_orden = Window.partitionBy(*POR_CAMION).orderBy("Inicio")
    cambia = (F.col("Lleno") != F.lag("Lleno").over(en_orden)).cast("int")
    return (
        intervalos.withColumn("Lleno", F.col("CargaUtil") >= TOLVA_LLENA_T)
        .withColumn("Cambia", F.coalesce(cambia, F.lit(0)))
        .withColumn("Periodo", F.sum("Cambia").over(en_orden))
    )


def si_causa(causa: str, valor: Column) -> Column:
    """Devuelve el valor solo en los intervalos de una causa."""
    return F.when(F.col("NombreCausa") == causa, valor)


def resumir_periodos(intervalos: DataFrame) -> DataFrame:
    """Deja una fila por periodo con lo que un ciclo necesita de él.

    Args:
        intervalos: la salida de ``numerar_periodos``.

    Returns:
        Los momentos, la carga útil y los segundos por causa de cada periodo.
    """
    zona = F.col("Zona")
    en_pala = zona.startswith("Frente")
    en_viaje = zona.startswith("Rampa") | (zona == "Estacionamiento")
    inicio = F.col("Inicio")
    duracion = F.col("Fin") - inicio
    segundos = [
        F.sum(si_causa(causa, duracion)).alias(f"Segundos{nombre}")
        for nombre, causa in CAUSAS_DEL_CICLO.items()
    ]
    en_destino = ~zona.startswith("Rampa") & ~en_pala
    return intervalos.groupBy(*POR_PERIODO, "InicioTurno", "Lleno").agg(
        F.min("Inicio").alias("PrimerInicio"),
        F.max("Fin").alias("UltimoFin"),
        F.max_by(si_causa(CARGA, zona), si_causa(CARGA, inicio)).alias("ZonaCarga"),
        F.min(si_causa(CARGA, inicio)).alias("InicioCarga"),
        F.max(F.when(en_viaje, F.col("Fin"))).alias("LlegadaPala"),
        F.min(F.when(en_destino, inicio)).alias("LlegadaDestino"),
        F.max(en_pala.cast("int")).alias("EnFrente"),
        F.max("CargaUtil").alias("CargaMaxima"),
        *segundos,
    )


def armar_ciclos(
    intervalos: DataFrame, turnos: DataFrame, equipos: DataFrame, rutas: DataFrame
) -> DataFrame:
    """Arma un ciclo por cada periodo con la tolva llena, con lo que lo precede y lo sigue.

    Args:
        intervalos: la salida de ``estados.armar_intervalos``.
        turnos: el catálogo de turnos.
        equipos: el catálogo de equipos.
        rutas: el destino de cada pala.

    Returns:
        La tabla ``ciclo``.
    """
    camiones = equipos.where(F.col("Tipo") == CAMION).select(
        "CodigoEquipo", "IdEquipo", "Material"
    )
    periodos = resumir_periodos(
        numerar_periodos(intervalos.join(F.broadcast(camiones), "CodigoEquipo", "left_semi"))
    )
    llenos = periodos.where("Lleno")
    antes = periodos.select(
        "IdTurno",
        "CodigoEquipo",
        (F.col("Periodo") + 1).alias("Periodo"),
        "ZonaCarga",
        "InicioCarga",
        "LlegadaPala",
        "SegundosColaPala",
        "SegundosCarga",
    )
    despues = periodos.select(
        "IdTurno",
        "CodigoEquipo",
        (F.col("Periodo") - 1).alias("Periodo"),
        "EnFrente",
        "SegundosRetorno",
    )
    unidos = (
        llenos.select(
            *POR_PERIODO,
            "InicioTurno",
            "PrimerInicio",
            "UltimoFin",
            "LlegadaDestino",
            "CargaMaxima",
            "SegundosAcarreo",
            "SegundosColaDestino",
            "SegundosDescarga",
        )
        .join(antes, POR_PERIODO)
        .join(despues, POR_PERIODO, "left")
    )
    palas = equipos.select(F.col("CodigoEquipo").alias("Pala"), F.col("IdEquipo").alias("IdPala"))
    duracion = turnos.select(
        "IdTurno",
        F.timestamp_diff("SECOND", "FechaHoraInicio", "FechaHoraFin").alias("DuracionTurno"),
    )
    # Un periodo que llega al fin del turno no alcanzó a descargar.
    fin_descarga = F.when(F.col("UltimoFin") < F.col("DuracionTurno"), F.col("UltimoFin"))
    descargo = F.col("FinDescarga").isNotNull()
    return (
        unidos.join(F.broadcast(duracion), "IdTurno")
        .join(F.broadcast(camiones), "CodigoEquipo")
        .withColumn("Pala", F.regexp_replace("ZonaCarga", "^Frente ", ""))
        .join(F.broadcast(palas), "Pala")
        .join(F.broadcast(rutas), "IdPala")
        .withColumn("FinDescarga", fin_descarga)
        .select(
            "IdTurno",
            "IdEquipo",
            "IdPala",
            "IdDestino",
            (F.floor(F.col("FinDescarga") / SEGUNDOS_POR_HORA) + 1)
            .cast("tinyint")
            .alias("IdHora"),
            "Material",
            fechar("LlegadaPala").alias("FechaHoraLlegadaPala"),
            fechar("InicioCarga").alias("FechaHoraInicioCarga"),
            fechar("PrimerInicio").alias("FechaHoraFinCarga"),
            fechar("LlegadaDestino").alias("FechaHoraLlegadaDestino"),
            fechar("FinDescarga").alias("FechaHoraFinDescarga"),
            a_minutos("SegundosColaPala").alias("MinutosColaPala"),
            a_minutos("SegundosCarga").alias("MinutosCarga"),
            F.when(F.col("LlegadaDestino").isNotNull(), a_minutos("SegundosAcarreo")).alias(
                "MinutosAcarreo"
            ),
            F.when(descargo, a_minutos("SegundosColaDestino")).alias("MinutosColaDestino"),
            F.when(descargo, a_minutos("SegundosDescarga")).alias("MinutosDescarga"),
            # El retorno está completo si el camión volvió a un frente.
            F.when(F.col("EnFrente") == 1, a_minutos("SegundosRetorno")).alias("MinutosRetorno"),
            F.when(descargo, F.col("CargaMaxima")).otherwise(0).cast("int").alias("Toneladas"),
        )
    )
