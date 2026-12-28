"""Revisa lo que llega de la mina: aparta lo inválido y deja una versión de cada dato.

Entradas  : las líneas de lecturas, paradas y control tal como llegaron (``Texto`` y ``Archivo``) y
            los catálogos ``turno`` y ``equipo`` (spec, sección 11).
Salidas   : lecturas, paradas y control con sus tipos y su turno, el motivo de cuarentena de cada
            lectura y las cuentas de cada error.
Ejecución : solo define funciones de PySpark; las usan el pipeline de Databricks, sus tareas y las
            pruebas.
"""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F  # noqa: N812

ESQUEMA_LECTURA = (
    "CodigoEquipo STRING, Mensaje INT, FechaHora TIMESTAMP_NTZ, Zona STRING, EnPosicion BOOLEAN,"
    " CargaUtilT INT, _corrupt_record STRING"
)
ESQUEMA_PARADA = (
    "IdParada INT, Secuencia INT, CodigoEquipo STRING, IdCausa TINYINT,"
    " FechaHoraInicio TIMESTAMP_NTZ, FechaHoraFin TIMESTAMP_NTZ,"
    " FechaHoraFinPrevisto TIMESTAMP_NTZ"
)
ESQUEMA_CONTROL = "CodigoEquipo STRING, Lecturas INT"
SEGUNDOS_POR_HORA = 3600
CARGA_MAXIMA_T = 400
ILEGIBLE, DESCONOCIDO = "ilegible", "equipo_desconocido"
RELOJ, CARGA_IMPOSIBLE = "reloj", "carga_imposible"
ARCHIVO_TARDIO = "reenvio"


def ubicar_archivo(lineas: DataFrame, turnos: DataFrame) -> DataFrame:
    """Agrega a cada línea su turno y el nombre de su archivo, que salen de la ruta.

    Args:
        lineas: ``Texto`` y ``Archivo``, con la ruta ``.../<fecha>_<letra>/<archivo>.json.gz``.
        turnos: el catálogo de turnos.

    Returns:
        Las líneas con ``IdTurno``, ``InicioTurno``, ``FinTurno`` y ``NombreArchivo``.
    """
    carpeta = r"(\d{4}-\d{2}-\d{2})_([AB])/([^/]+)\.json\.gz$"
    claves = turnos.select(
        "IdTurno",
        F.date_format("Fecha", "yyyy-MM-dd").alias("Dia"),
        "Letra",
        F.col("FechaHoraInicio").alias("InicioTurno"),
        F.col("FechaHoraFin").alias("FinTurno"),
    )
    partes = lineas.select(
        "Texto",
        "Archivo",
        F.regexp_extract("Archivo", carpeta, 1).alias("Dia"),
        F.regexp_extract("Archivo", carpeta, 2).alias("Letra"),
        F.regexp_extract("Archivo", carpeta, 3).alias("NombreArchivo"),
    )
    return partes.join(F.broadcast(claves), ["Dia", "Letra"]).drop("Dia", "Letra")


def revisar_lecturas(lineas: DataFrame, turnos: DataFrame, equipos: DataFrame) -> DataFrame:
    """Interpreta cada línea y anota la primera regla de cuarentena que incumple.

    Args:
        lineas: las líneas de lecturas tal como llegaron.
        turnos: el catálogo de turnos.
        equipos: el catálogo de equipos.

    Returns:
        Una fila por línea, con los campos de la lectura y ``Motivo``, vacío si pasa.
    """
    conocidos = equipos.select("CodigoEquipo", F.lit(True).alias("Conocido"))
    campos = (
        ubicar_archivo(lineas, turnos)
        .withColumn("campos", F.from_json("Texto", ESQUEMA_LECTURA))
        .select("*", "campos.*")
        .drop("campos")
        .join(F.broadcast(conocidos), "CodigoEquipo", "left")
    )
    legible = F.col("_corrupt_record").isNull() & F.col("FechaHora").isNotNull()
    en_turno = (F.col("FechaHora") >= F.col("InicioTurno")) & (
        F.col("FechaHora") < F.col("FinTurno")
    )
    carga_posible = F.coalesce(F.col("CargaUtilT"), F.lit(0)).between(0, CARGA_MAXIMA_T)
    motivo = (
        F.when(~legible, ILEGIBLE)
        .when(F.col("Conocido").isNull(), DESCONOCIDO)
        .when(~en_turno, RELOJ)
        .when(~carga_posible, CARGA_IMPOSIBLE)
    )
    return campos.withColumn("Motivo", motivo).drop("_corrupt_record", "Conocido", "FinTurno")


def interpretar_paradas(lineas: DataFrame, turnos: DataFrame) -> DataFrame:
    """Da a cada mensaje de parada sus campos y su turno.

    Args:
        lineas: las líneas de paradas tal como llegaron.
        turnos: el catálogo de turnos.

    Returns:
        Una fila por mensaje.
    """
    return (
        ubicar_archivo(lineas, turnos)
        .withColumn("campos", F.from_json("Texto", ESQUEMA_PARADA))
        .select("IdTurno", "NombreArchivo", "campos.*")
    )


def interpretar_control(lineas: DataFrame, turnos: DataFrame) -> DataFrame:
    """Lee el control: cuántas lecturas tomó cada equipo en cada hora del turno.

    Args:
        lineas: las líneas de control tal como llegaron, de archivos ``hora_NN``.
        turnos: el catálogo de turnos.

    Returns:
        Una fila por turno, hora y equipo.
    """
    hora = F.regexp_extract("NombreArchivo", r"hora_(\d+)", 1).cast("int")
    return (
        ubicar_archivo(lineas, turnos)
        .withColumn("campos", F.from_json("Texto", ESQUEMA_CONTROL))
        .select("IdTurno", hora.alias("HoraTurno"), "campos.*")
    )


def numerar_hora() -> Column:
    """Da la hora del turno de una lectura, desde 1. Pide ``InicioTurno`` y ``FechaHora``."""
    segundos = F.timestamp_diff("SECOND", F.col("InicioTurno"), F.col("FechaHora"))
    return F.floor(segundos / SEGUNDOS_POR_HORA).cast("int") + 1


def tomar_ultima(filas: DataFrame, claves: list[str], orden: str) -> DataFrame:
    """Deja, por clave, la fila de mayor orden. En el pipeline lo hace AUTO CDC.

    Args:
        filas: las filas con repetidas o con versiones.
        claves: columnas que identifican cada dato.
        orden: columna que ordena las versiones.

    Returns:
        Una fila por clave.
    """
    ventana = Window.partitionBy(*claves).orderBy(F.col(orden).desc())
    return (
        filas.withColumn("Puesto", F.row_number().over(ventana)).where("Puesto = 1").drop("Puesto")
    )


def depurar_lecturas(revisadas: DataFrame) -> DataFrame:
    """Deja las lecturas que pasan las reglas, una por equipo y hora de reloj.

    Args:
        revisadas: la salida de ``revisar_lecturas``.

    Returns:
        La tabla ``lectura``.
    """
    validas = revisadas.where("Motivo IS NULL")
    return tomar_ultima(validas, ["CodigoEquipo", "FechaHora"], "Mensaje").drop(
        "Texto", "Archivo", "NombreArchivo", "Motivo"
    )


def depurar_paradas(mensajes: DataFrame) -> DataFrame:
    """Deja de cada parada su mensaje de mayor secuencia.

    Args:
        mensajes: la salida de ``interpretar_paradas``.

    Returns:
        La tabla ``parada``.
    """
    return tomar_ultima(mensajes, ["IdParada"], "Secuencia").drop("NombreArchivo")


def apartar(revisadas: DataFrame) -> DataFrame:
    """Arma la tabla ``cuarentena``: la línea completa y la regla que incumple."""
    return revisadas.where("Motivo IS NOT NULL").select("Motivo", "Texto", "Archivo")


def marcar_tardias() -> Column:
    """Indica si la lectura reenviada es de una hora cuyo archivo no la traía.

    Pide las columnas ``HoraTurno`` y ``NombreArchivo`` de las lecturas que pasan las reglas.

    Returns:
        Verdadero en una lectura tardía.
    """
    hora_archivo = F.concat(F.lit("hora_"), F.lpad("HoraTurno", 2, "0"))
    ventana = Window.partitionBy("IdTurno", "CodigoEquipo", "HoraTurno")
    a_tiempo = F.max(F.when(F.col("NombreArchivo") == hora_archivo, 1).otherwise(0)).over(ventana)
    return (F.col("NombreArchivo") == ARCHIVO_TARDIO) & (a_tiempo == 0)


def contar_errores(revisadas: DataFrame, mensajes: DataFrame) -> dict[str, int]:
    """Cuenta cada error de la spec, sección 11.

    Args:
        revisadas: la salida de ``revisar_lecturas``.
        mensajes: la salida de ``interpretar_paradas``.

    Returns:
        La cuenta de cada error por su nombre.
    """
    cuentas = {
        fila["Motivo"]: fila["count"]
        for fila in revisadas.where("Motivo IS NOT NULL").groupBy("Motivo").count().collect()
    }
    validas = revisadas.where("Motivo IS NULL").withColumn("HoraTurno", numerar_hora())
    cuentas["repetida"] = (
        validas.count() - validas.select("CodigoEquipo", "FechaHora").distinct().count()
    )

    envio = Window.partitionBy("IdTurno", "CodigoEquipo").orderBy("Mensaje")
    reenviadas = validas.where(F.col("NombreArchivo") == ARCHIVO_TARDIO).select(
        "FechaHora", F.lag("FechaHora").over(envio).alias("Anterior")
    )
    cuentas["desorden"] = reenviadas.where("FechaHora < Anterior").count()
    # Spark no admite una ventana dentro del filtro: primero se marca y después se cuenta.
    cuentas["tardia"] = validas.withColumn("Tardia", marcar_tardias()).where("Tardia").count()

    paradas = mensajes.groupBy("IdParada").agg(
        F.count_distinct("IdCausa").alias("Causas"),
        F.max(
            F.when((F.col("Secuencia") == 1) & (F.col("NombreArchivo") == ARCHIVO_TARDIO), 1)
        ).alias("AperturaTardia"),
    )
    cuentas["paradas_corregidas"] = paradas.where("Causas > 1").count()
    cuentas["aperturas_atrasadas"] = paradas.where("AperturaTardia = 1").count()
    return cuentas
