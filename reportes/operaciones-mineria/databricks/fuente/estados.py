"""Deduce qué hace cada equipo en cada lectura y junta las lecturas seguidas en estados.

Entradas  : las tablas ``lectura`` y ``parada`` y los catálogos ``turno``, ``equipo`` y ``causa``.
Salidas   : los intervalos de cada equipo y la tabla ``estado`` (una fila por intervalo), con las
            reglas de la spec, sección 11.
Ejecución : solo define funciones de PySpark; las usan el pipeline de Databricks y las pruebas.
"""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F  # noqa: N812

PALA, CAMION = "Pala", "Camión"
CARGA, ACARREO, DESCARGA, RETORNO = "Carga", "Acarreo", "Descarga", "Retorno"
COLA_PALA, COLA_DESTINO, ESPERA_CAMION = "Cola en pala", "Cola en destino", "Espera de camión"
TOLVA_LLENA_T = 205
SEGUNDOS_POR_DECIMA = 6
SEGUNDOS_POR_HORA = 3600
POR_EQUIPO = ["IdTurno", "CodigoEquipo"]


def a_minutos(segundos: str | Column) -> Column:
    """Expresa una duración en minutos con un decimal; vacía cuenta cero."""
    decimas = F.floor(F.coalesce(segundos, F.lit(0)) / SEGUNDOS_POR_DECIMA)
    return (decimas / 10).cast("decimal(5,1)")


def fechar(segundos: str | Column) -> Column:
    """Convierte los segundos desde el inicio del turno en fecha y hora."""
    return F.timestamp_add("SECOND", F.col(segundos), F.col("InicioTurno"))


def deducir_causa_por_senal() -> Column:
    """Nombra lo que hace un equipo sin parada, según su zona, su posición y su tolva."""
    en_posicion = F.col("EnPosicion")
    zona = F.col("Zona")
    en_viaje = zona.startswith("Rampa") | (zona == "Estacionamiento")
    return (
        F.when((F.col("Tipo") == PALA) & en_posicion, CARGA)
        .when(F.col("Tipo") == PALA, ESPERA_CAMION)
        .when(zona.startswith("Frente") & en_posicion, CARGA)
        .when(zona.startswith("Frente"), COLA_PALA)
        .when(en_viaje & (F.col("CargaUtilT") >= TOLVA_LLENA_T), ACARREO)
        .when(en_viaje, RETORNO)
        .when(en_posicion, DESCARGA)
        .otherwise(COLA_DESTINO)
    )


def deducir_causa(
    lecturas: DataFrame, paradas: DataFrame, equipos: DataFrame, causas: DataFrame
) -> DataFrame:
    """Da a cada lectura su causa: la de la parada que la cubre o, sin ella, la de su señal.

    Args:
        lecturas: la tabla ``lectura``.
        paradas: la tabla ``parada``.
        equipos: el catálogo de equipos.
        causas: el catálogo de causas.

    Returns:
        Las lecturas con ``IdCausa``, ``NombreCausa``, ``IdParada`` y el fin previsto.
    """
    vigentes = paradas.select(
        F.col("IdTurno").alias("TurnoParada"),
        F.col("CodigoEquipo").alias("EquipoParada"),
        "IdParada",
        F.col("IdCausa").alias("IdCausaParada"),
        "FechaHoraInicio",
        "FechaHoraFin",
        "FechaHoraFinPrevisto",
    )
    cubre = (
        (F.col("IdTurno") == F.col("TurnoParada"))
        & (F.col("CodigoEquipo") == F.col("EquipoParada"))
        & (F.col("FechaHora") >= F.col("FechaHoraInicio"))
        & (F.col("FechaHoraFin").isNull() | (F.col("FechaHora") < F.col("FechaHoraFin")))
    )
    por_senal = causas.select(
        F.col("NombreCausa").alias("CausaSenal"), F.col("IdCausa").alias("IdCausaSenal")
    )
    return (
        lecturas.join(F.broadcast(equipos.select("CodigoEquipo", "Tipo")), "CodigoEquipo")
        .join(F.broadcast(vigentes), cubre, "left")
        .withColumn("CausaSenal", deducir_causa_por_senal())
        .join(F.broadcast(por_senal), "CausaSenal")
        .withColumn("IdCausa", F.coalesce("IdCausaParada", "IdCausaSenal"))
        .join(F.broadcast(causas.select("IdCausa", "NombreCausa")), "IdCausa")
        .select(
            "IdTurno",
            "InicioTurno",
            "CodigoEquipo",
            "FechaHora",
            "Zona",
            "CargaUtilT",
            "IdCausa",
            "NombreCausa",
            "IdParada",
            "FechaHoraFinPrevisto",
        )
    )


def armar_intervalos(lecturas: DataFrame) -> DataFrame:
    """Junta las lecturas seguidas de un equipo con la misma causa, zona y parada.

    El último intervalo de un turno termina al final de la última hora recibida.

    Args:
        lecturas: la salida de ``deducir_causa``.

    Returns:
        Una fila por intervalo, con ``Inicio`` y ``Fin`` en segundos desde el inicio del turno.
    """
    en_orden = Window.partitionBy(*POR_EQUIPO).orderBy("Segundo")
    clave = F.struct("IdCausa", "Zona", "IdParada")
    cambios = (
        lecturas.withColumn(
            "Segundo", F.timestamp_diff("SECOND", F.col("InicioTurno"), F.col("FechaHora"))
        )
        .withColumn("Ultimo", F.max("Segundo").over(Window.partitionBy(*POR_EQUIPO)))
        .withColumn("Nuevo", ~clave.eqNullSafe(F.lag(clave).over(en_orden)))
        .where("Nuevo")
    )
    # La mina se mueve en décimas de minuto: la primera lectura cae hasta 5 segundos después.
    empezados = cambios.withColumn(
        "Inicio", F.col("Segundo") - F.col("Segundo") % SEGUNDOS_POR_DECIMA
    )
    fin_recibido = (F.floor(F.col("Ultimo") / SEGUNDOS_POR_HORA) + 1) * SEGUNDOS_POR_HORA
    siguiente = F.lead("Inicio").over(Window.partitionBy(*POR_EQUIPO).orderBy("Inicio"))
    return empezados.select(
        "IdTurno",
        "InicioTurno",
        "CodigoEquipo",
        "IdCausa",
        "NombreCausa",
        "Zona",
        "Inicio",
        F.coalesce(siguiente, fin_recibido).alias("Fin"),
        F.coalesce("CargaUtilT", F.lit(0)).alias("CargaUtil"),
        "FechaHoraFinPrevisto",
    )


def armar_estado(intervalos: DataFrame, equipos: DataFrame, causas: DataFrame) -> DataFrame:
    """Da a los intervalos la forma de la tabla ``estado``.

    Args:
        intervalos: la salida de ``armar_intervalos``.
        equipos: el catálogo de equipos.
        causas: el catálogo de causas.

    Returns:
        Una fila por intervalo de un equipo.
    """
    return (
        intervalos.join(F.broadcast(equipos.select("CodigoEquipo", "IdEquipo")), "CodigoEquipo")
        .join(F.broadcast(causas.select("IdCausa", "IdCategoria")), "IdCausa")
        .select(
            "IdTurno",
            "IdEquipo",
            "IdCategoria",
            "IdCausa",
            F.col("Zona").alias("Lugar"),
            fechar("Inicio").alias("FechaHoraInicio"),
            fechar("Fin").alias("FechaHoraFin"),
            "FechaHoraFinPrevisto",
            a_minutos(F.col("Fin") - F.col("Inicio")).alias("Minutos"),
        )
    )
