# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

"""Aplica las reglas de calidad R1 a R5, R7 y R8 a las cargas de bronze y arma la capa silver.

Entradas  : los DataFrame de persona, contrato y plaza, con todas sus cargas y su FechaCarga.
Salidas   : persona, contrato y plaza limpias, y hallazgo (una fila por fila detectada).
Ejecución : solo define funciones; lo llama nb_silver con %run. La referencia en Python es
            generadores/salud/calidad.py y las dos tienen que dar las mismas filas.
"""

from pyspark.sql import Column, DataFrame, Window
from pyspark.sql import functions as F

COLUMNAS = {
    "persona": (
        "CodigoPersona",
        "IdServicio",
        "IdGrupo",
        "FechaIngreso",
        "FechaSalida",
        "IdMotivo",
    ),
    "contrato": (
        "IdContrato",
        "CodigoPersona",
        "IdTipoContrato",
        "FechaInicio",
        "FechaVencimiento",
    ),
    "plaza": ("IdPlaza", "IdServicio", "IdGrupo", "FechaApertura", "FechaCobertura"),
}
CLAVES = {"persona": "CodigoPersona", "contrato": "IdContrato", "plaza": "IdPlaza"}
REGLAS_BLOQUEANTES = ("R2", "R3", "R4", "R5")
# Parte de una carga desde la que una regla bloqueante detiene la publicación.
UMBRAL_BLOQUEO = 0.01
# Un contrato sin vencimiento no tiene fin.
FIN_ABIERTO = "9999-12-31"


def armar_hallazgo(filas: DataFrame, tabla: str, regla: str, accion: str) -> DataFrame:
    """Convierte las filas detectadas al formato común del registro de calidad.

    Args:
        filas: filas con FechaCarga y las columnas de la tabla.
        tabla: persona, contrato o plaza.
        regla: código de la regla.
        accion: cuarentena, quitada o aviso.

    Returns:
        Una fila por detección, con la fila original en JSON.
    """
    return filas.select(
        F.lit(tabla).alias("Tabla"),
        F.lit(regla).alias("Regla"),
        F.lit(accion).alias("Accion"),
        F.col("FechaCarga"),
        F.to_json(F.struct(*COLUMNAS[tabla]), {"ignoreNullFields": "false"}).alias("Fila"),
    )


def quitar_repetidas(filas: DataFrame, tabla: str) -> tuple[DataFrame, DataFrame, DataFrame]:
    """R1: quita las copias exactas y aparta las claves repetidas con datos distintos.

    Args:
        filas: todas las cargas de una tabla.
        tabla: persona, contrato o plaza.

    Returns:
        Las filas distintas de cada carga, las que quedan con clave única y los hallazgos.
    """
    contadas = filas.groupBy("FechaCarga", *COLUMNAS[tabla]).count()
    copias = contadas.where(F.col("count") > 1).withColumn(
        "Copia", F.explode(F.sequence(F.lit(2), F.col("count").cast("int")))
    )
    distintas = contadas.drop("count")
    ventana = Window.partitionBy("FechaCarga", CLAVES[tabla])
    marcadas = distintas.withColumn("Veces", F.count(F.lit(1)).over(ventana))
    unicas = marcadas.where(F.col("Veces") == 1).drop("Veces")
    hallazgos = armar_hallazgo(copias, tabla, "R1", "quitada").unionByName(
        armar_hallazgo(marcadas.where(F.col("Veces") > 1), tabla, "R1", "cuarentena")
    )
    return distintas, unicas, hallazgos


def revisar_personas(filas: DataFrame, cantidad_motivos: int) -> tuple[DataFrame, DataFrame]:
    """Aplica R2, R3, R7 y R8 y deja la última fila aceptada de cada persona.

    Args:
        filas: filas de persona sin repetidas.
        cantidad_motivos: motivos del catálogo; el último es «No declarado».

    Returns:
        La tabla persona limpia y los hallazgos.
    """
    incompleta = (
        F.col("IdServicio").isNull() | F.col("IdGrupo").isNull() | F.col("FechaIngreso").isNull()
    )
    salida_invalida = F.col("FechaSalida").isNotNull() & ~(
        (F.col("FechaIngreso") <= F.col("FechaSalida"))
        & (F.col("FechaSalida") <= F.col("FechaCarga"))
    )
    completas = filas.where(~incompleta)
    validas = completas.where(~salida_invalida)
    motivo_ajeno = F.col("IdMotivo").isNotNull() & ~F.col("IdMotivo").between(1, cantidad_motivos)

    historia = Window.partitionBy("CodigoPersona").orderBy("FechaCarga")
    reciente = Window.partitionBy("CodigoPersona").orderBy(F.col("FechaCarga").desc())
    con_servicio = validas.withColumn("ServicioAceptado", F.first("IdServicio").over(historia))
    cambiadas = con_servicio.where(F.col("IdServicio") != F.col("ServicioAceptado"))

    limpia = (
        con_servicio.withColumn("Orden", F.row_number().over(reciente))
        .where(F.col("Orden") == 1)
        .withColumn("IdServicio", F.col("ServicioAceptado"))
        .withColumn(
            "IdMotivo",
            F.when(motivo_ajeno, F.lit(cantidad_motivos))
            .otherwise(F.col("IdMotivo"))
            .cast(filas.schema["IdMotivo"].dataType),
        )
        .select(*COLUMNAS["persona"])
    )
    hallazgos = (
        armar_hallazgo(filas.where(incompleta), "persona", "R2", "cuarentena")
        .unionByName(
            armar_hallazgo(completas.where(salida_invalida), "persona", "R3", "cuarentena")
        )
        .unionByName(armar_hallazgo(cambiadas, "persona", "R7", "aviso"))
        .unionByName(armar_hallazgo(validas.where(motivo_ajeno), "persona", "R8", "aviso"))
    )
    return limpia, hallazgos


def se_cruzan(primero: Column, segundo: Column) -> Column:
    """Indica si dos contratos de distinta clave tienen algún día en común.

    Args:
        primero: un contrato, como struct.
        segundo: otro contrato, como struct.

    Returns:
        La condición.
    """
    fin_abierto = F.lit(FIN_ABIERTO).cast("date")
    return (
        (primero["IdContrato"] != segundo["IdContrato"])
        & (primero["FechaInicio"] <= F.coalesce(segundo["FechaVencimiento"], fin_abierto))
        & (segundo["FechaInicio"] <= F.coalesce(primero["FechaVencimiento"], fin_abierto))
    )


def sumar_contrato(estado: Column, fila: Column) -> Column:
    """Decide si una versión de contrato se acepta, dadas las aceptadas antes de la misma persona.

    Args:
        estado: struct con las primeras versiones aceptadas, las aceptadas y las apartadas.
        fila: la versión que sigue en orden de carga.

    Returns:
        El estado con la fila sumada a donde corresponde.
    """
    cruza = F.exists(estado["Previas"], lambda previa: se_cruzan(previa, fila))
    conocida = F.exists(
        estado["Previas"],
        lambda previa: (
            (previa["IdContrato"] == fila["IdContrato"])
            & (previa["FechaInicio"] == fila["FechaInicio"])
        ),
    )
    nueva_fila = F.array(fila)
    return F.struct(
        F.when(~cruza & ~conocida, F.concat(estado["Previas"], nueva_fila))
        .otherwise(estado["Previas"])
        .alias("Previas"),
        F.when(~cruza, F.concat(estado["Aceptadas"], nueva_fila))
        .otherwise(estado["Aceptadas"])
        .alias("Aceptadas"),
        F.when(cruza, F.concat(estado["Apartadas"], nueva_fila))
        .otherwise(estado["Apartadas"])
        .alias("Apartadas"),
    )


def revisar_contratos(filas: DataFrame, planilla: DataFrame) -> tuple[DataFrame, DataFrame]:
    """Aplica R4 y R5 y deja la última versión aceptada de cada contrato.

    Args:
        filas: filas de contrato sin repetidas.
        planilla: FechaCarga y CodigoPersona de las personas de cada carga.

    Returns:
        La historia de contratos y los hallazgos.
    """
    claves_planilla = ["FechaCarga", "CodigoPersona"]
    huerfanas = filas.join(planilla, claves_planilla, "left_anti")
    conocidas = filas.join(planilla, claves_planilla, "left_semi")

    # El orden de los campos es el orden de revisión: carga, inicio y clave.
    version = F.struct(
        "FechaCarga",
        "FechaInicio",
        "IdContrato",
        "CodigoPersona",
        "IdTipoContrato",
        "FechaVencimiento",
    )
    por_persona = conocidas.groupBy("CodigoPersona").agg(
        F.sort_array(F.collect_list(version)).alias("Versiones")
    )
    vacia = F.slice("Versiones", 1, 0)
    revisadas = por_persona.select(
        F.aggregate(
            "Versiones",
            F.struct(vacia.alias("Previas"), vacia.alias("Aceptadas"), vacia.alias("Apartadas")),
            sumar_contrato,
        ).alias("Estado")
    )
    aceptadas = revisadas.select(F.inline("Estado.Aceptadas"))
    apartadas = revisadas.select(F.inline("Estado.Apartadas"))

    reciente = Window.partitionBy("IdContrato", "FechaInicio").orderBy(F.col("FechaCarga").desc())
    limpia = (
        aceptadas.withColumn("Orden", F.row_number().over(reciente))
        .where(F.col("Orden") == 1)
        .select(*COLUMNAS["contrato"])
    )
    hallazgos = armar_hallazgo(huerfanas, "contrato", "R4", "cuarentena").unionByName(
        armar_hallazgo(apartadas, "contrato", "R5", "cuarentena")
    )
    return limpia, hallazgos


def revisar_cargas(
    persona: DataFrame, contrato: DataFrame, plaza: DataFrame, cantidad_motivos: int
) -> dict[str, DataFrame]:
    """Revisa todas las cargas y reconstruye las tablas limpias.

    Args:
        persona: cargas de persona.
        contrato: cargas de contrato.
        plaza: cargas de plaza.
        cantidad_motivos: motivos del catálogo.

    Returns:
        persona, contrato, plaza y hallazgo.
    """
    distintas_persona, unicas_persona, repetidas_persona = quitar_repetidas(persona, "persona")
    _, unicas_contrato, repetidas_contrato = quitar_repetidas(contrato, "contrato")
    _, unicas_plaza, repetidas_plaza = quitar_repetidas(plaza, "plaza")

    planilla = distintas_persona.select("FechaCarga", "CodigoPersona").distinct()
    limpia_persona, hallazgos_persona = revisar_personas(unicas_persona, cantidad_motivos)
    limpia_contrato, hallazgos_contrato = revisar_contratos(unicas_contrato, planilla)

    reciente = Window.partitionBy("IdPlaza").orderBy(F.col("FechaCarga").desc())
    limpia_plaza = (
        unicas_plaza.withColumn("Orden", F.row_number().over(reciente))
        .where(F.col("Orden") == 1)
        .select(*COLUMNAS["plaza"])
    )
    hallazgo = (
        repetidas_persona.unionByName(repetidas_contrato)
        .unionByName(repetidas_plaza)
        .unionByName(hallazgos_persona)
        .unionByName(hallazgos_contrato)
    )
    return {
        "persona": limpia_persona,
        "contrato": limpia_contrato,
        "plaza": limpia_plaza,
        "hallazgo": hallazgo,
    }


def listar_bloqueos(hallazgo: DataFrame, cargas: dict[str, DataFrame]) -> list[str]:
    """Lista las cargas donde una regla bloqueante llega a su umbral.

    Args:
        hallazgo: el registro de calidad.
        cargas: las cargas revisadas, por tabla.

    Returns:
        Una línea por regla, tabla y carga que bloquea; vacía si se puede publicar.
    """
    filas_por_carga = None
    for tabla, filas in cargas.items():
        conteo = filas.groupBy("FechaCarga").count().withColumn("Tabla", F.lit(tabla))
        filas_por_carga = (
            conteo if filas_por_carga is None else filas_por_carga.unionByName(conteo)
        )
    excedidas = (
        hallazgo.where(F.col("Regla").isin(*REGLAS_BLOQUEANTES))
        .groupBy("Tabla", "Regla", "FechaCarga")
        .agg(F.count(F.lit(1)).alias("Detectadas"))
        .join(filas_por_carga, ["Tabla", "FechaCarga"])
        .where(F.col("Detectadas") >= F.col("count") * UMBRAL_BLOQUEO)
        .orderBy("FechaCarga", "Regla")
    )
    return [
        f"{f['Regla']} en {f['Tabla']}, carga {f['FechaCarga']}: {f['Detectadas']} de {f['count']}"
        for f in excedidas.collect()
    ]


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
