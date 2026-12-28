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

from datetime import date

from pyspark.sql import DataFrame, Row, Window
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


def armar_hallazgo(filas: DataFrame, tabla: str, regla: str, accion: str) -> DataFrame:
    """Da a las filas detectadas el formato del registro de calidad, con la fila en JSON."""
    return filas.select(
        F.lit(tabla).alias("Tabla"),
        F.lit(regla).alias("Regla"),
        F.lit(accion).alias("Accion"),
        F.col("FechaCarga"),
        F.to_json(F.struct(*COLUMNAS[tabla]), {"ignoreNullFields": "false"}).alias("Fila"),
    )


def tomar_ultima(filas: DataFrame, *claves: str) -> DataFrame:
    """Deja, por clave, la fila de la carga más reciente."""
    ventana = Window.partitionBy(*claves).orderBy(F.col("FechaCarga").desc())
    return filas.withColumn("Orden", F.row_number().over(ventana)).where("Orden = 1").drop("Orden")


def quitar_repetidas(filas: DataFrame, tabla: str) -> tuple[DataFrame, DataFrame, DataFrame]:
    """R1: devuelve las filas distintas, las de clave única y lo detectado."""
    todas = filas.select("FechaCarga", *COLUMNAS[tabla])
    distintas = todas.dropDuplicates()
    copias = todas.exceptAll(distintas)
    ventana = Window.partitionBy("FechaCarga", CLAVES[tabla])
    marcadas = distintas.withColumn("Veces", F.count("*").over(ventana))
    unicas = marcadas.where("Veces = 1").drop("Veces")
    # Una clave con datos distintos en la misma carga no se puede resolver: va entera a cuarentena.
    hallazgos = armar_hallazgo(copias, tabla, "R1", "quitada").unionByName(
        armar_hallazgo(marcadas.where("Veces > 1"), tabla, "R1", "cuarentena")
    )
    return distintas, unicas, hallazgos


def revisar_personas(filas: DataFrame, cantidad_motivos: int) -> tuple[DataFrame, DataFrame]:
    """R2, R3, R7 y R8: devuelve la tabla persona limpia y lo detectado."""
    incompleta = "IdServicio IS NULL OR IdGrupo IS NULL OR FechaIngreso IS NULL"
    salida_invalida = "FechaSalida < FechaIngreso OR FechaSalida > FechaCarga"
    completas = filas.where(f"NOT ({incompleta})")
    validas = completas.where(f"FechaSalida IS NULL OR NOT ({salida_invalida})")
    # El último motivo del catálogo es «No declarado».
    motivo_ajeno = ~F.col("IdMotivo").between(1, cantidad_motivos)

    # R7: cada persona se queda con el servicio de su primera fila aceptada.
    historia = Window.partitionBy("CodigoPersona").orderBy("FechaCarga")
    con_servicio = validas.withColumn("ServicioAceptado", F.first("IdServicio").over(historia))
    cambiadas = con_servicio.where("IdServicio != ServicioAceptado")

    tipo_motivo = filas.schema["IdMotivo"].dataType
    limpia = (
        tomar_ultima(con_servicio, "CodigoPersona")
        .withColumn("IdServicio", F.col("ServicioAceptado"))
        .withColumn(
            "IdMotivo",
            F.when(motivo_ajeno, F.lit(cantidad_motivos))
            .otherwise(F.col("IdMotivo"))
            .cast(tipo_motivo),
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


def listar_traslapes(contratos: list[Row]) -> list[tuple[int, date]]:
    """R5: devuelve los contratos que se cruzan con otro ya aceptado de la misma persona."""
    aceptados: dict[str, list[Row]] = {}
    apartados = []
    orden = sorted(contratos, key=lambda c: (c.FechaCarga, c.FechaInicio, c.IdContrato))
    for nuevo in orden:
        previos = aceptados.setdefault(nuevo.CodigoPersona, [])
        if any(
            previo.IdContrato != nuevo.IdContrato
            and previo.FechaInicio <= (nuevo.FechaVencimiento or date.max)
            and nuevo.FechaInicio <= (previo.FechaVencimiento or date.max)
            for previo in previos
        ):
            apartados.append((nuevo.IdContrato, nuevo.FechaInicio))
        else:
            previos.append(nuevo)
    return apartados


def revisar_contratos(filas: DataFrame, planilla: DataFrame) -> tuple[DataFrame, DataFrame]:
    """R4 y R5: devuelve la historia de contratos y lo detectado."""
    huerfanas = filas.join(planilla, ["FechaCarga", "CodigoPersona"], "left_anti")
    conocidas = filas.join(planilla, ["FechaCarga", "CodigoPersona"], "left_semi")

    # Cada contrato se revisa una vez, con la primera carga en que aparece. Son pocos miles de
    # filas, así que el recorrido en orden va en el driver.
    contrato = ["IdContrato", "FechaInicio"]
    primera = Window.partitionBy(*contrato).orderBy("FechaCarga")
    primeras = conocidas.withColumn("Orden", F.row_number().over(primera)).where("Orden = 1")
    traslapes = filas.sparkSession.createDataFrame(
        listar_traslapes(primeras.collect()), conocidas.select(*contrato).schema
    )
    apartadas = conocidas.join(traslapes, contrato, "left_semi")
    aceptadas = conocidas.join(traslapes, contrato, "left_anti")

    limpia = tomar_ultima(aceptadas, *contrato).select(*COLUMNAS["contrato"])
    hallazgos = armar_hallazgo(huerfanas, "contrato", "R4", "cuarentena").unionByName(
        armar_hallazgo(apartadas, "contrato", "R5", "cuarentena")
    )
    return limpia, hallazgos


def revisar_cargas(
    persona: DataFrame, contrato: DataFrame, plaza: DataFrame, cantidad_motivos: int
) -> dict[str, DataFrame]:
    """Revisa todas las cargas y devuelve persona, contrato, plaza y hallazgo."""
    distintas_persona, unicas_persona, repetidas_persona = quitar_repetidas(persona, "persona")
    _, unicas_contrato, repetidas_contrato = quitar_repetidas(contrato, "contrato")
    _, unicas_plaza, repetidas_plaza = quitar_repetidas(plaza, "plaza")

    planilla = distintas_persona.select("FechaCarga", "CodigoPersona").distinct()
    limpia_persona, hallazgos_persona = revisar_personas(unicas_persona, cantidad_motivos)
    limpia_contrato, hallazgos_contrato = revisar_contratos(unicas_contrato, planilla)
    limpia_plaza = tomar_ultima(unicas_plaza, "IdPlaza").select(*COLUMNAS["plaza"])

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
    """Lista dónde una regla bloqueante llega a su umbral; vacía si se puede publicar."""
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
