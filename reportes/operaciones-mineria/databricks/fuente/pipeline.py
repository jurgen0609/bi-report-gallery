"""Lleva lo que envía la mina de los archivos a gold, con sus reglas de calidad y su cuarentena.

Entradas  : los archivos del volumen ``mina.origen`` (lecturas, paradas, control y catálogos), las
            consultas de ``gold/`` y el diccionario de ``mina.diccionario``.
Salidas   : las tablas de bronze (una fila por línea recibida), silver y gold del esquema
            ``mina.esquema``.
Ejecución : pipeline declarativo de Lakeflow; cada corrida lee solo los archivos nuevos.
"""

from pathlib import Path

import calidad
import ciclos
import esquema
import estados
from pyspark import pipelines as dp
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: N812

spark = SparkSession.getActiveSession()
ORIGEN = spark.conf.get("mina.origen")
DESTINO = spark.conf.get("mina.esquema")
FUENTE = Path(spark.conf.get("mina.fuente"))
DICCIONARIO = esquema.leer_diccionario(
    Path(spark.conf.get("mina.diccionario")).read_text(encoding="utf-8")
)
# Sin esta propiedad, Delta rechaza crear una tabla con fechas sin zona horaria.
FECHAS_SIN_ZONA = {"delta.feature.timestampNtz": "supported"}
CATALOGOS = {
    "turno": "Turnos del período",
    "hora": "Horas de un turno",
    "equipo": "Palas y camiones",
    "categoria": "Categorías de tiempo",
    "causa": "Causas de tiempo",
    "destino": "Destinos del material",
    "regla": "Reglas de la lista de acción",
    "plan_hora": "Plan de toneladas por hora y pala",
    "ruta": "Destino de cada pala",
}
REGLAS = {
    "se_puede_leer": calidad.ILEGIBLE,
    "equipo_del_catalogo": calidad.DESCONOCIDO,
    "reloj_dentro_del_turno": calidad.RELOJ,
    "carga_posible": calidad.CARGA_IMPOSIBLE,
}


def leer_lineas(flujo: str) -> DataFrame:
    """Lee solo los archivos nuevos de un flujo, una fila por línea, tal como llegaron."""
    return (
        spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "text")
        .load(f"{ORIGEN}/{flujo}")
        .select(F.col("value").alias("Texto"), F.col("_metadata.file_path").alias("Archivo"))
    )


def publicar_bronze(flujo: str, tabla: str) -> None:
    """Declara la tabla de bronze de un flujo."""

    @dp.table(name=tabla, comment=f"Cada línea de {flujo}, tal como llegó")
    def leer_flujo() -> DataFrame:
        return leer_lineas(flujo)


def publicar_catalogo(nombre: str, descripcion: str) -> None:
    """Declara la tabla de un catálogo."""

    @dp.materialized_view(name=nombre, comment=descripcion, table_properties=FECHAS_SIN_ZONA)
    def leer_catalogo() -> DataFrame:
        return spark.read.parquet(f"{ORIGEN}/catalogos/{nombre}.parquet")


def publicar_gold(nombre: str) -> None:
    """Declara una tabla de gold a partir de su consulta y de su entrada del diccionario."""
    tabla = DICCIONARIO[nombre]
    consulta = (FUENTE.parent / "gold" / f"{nombre}.sql").read_text(encoding="utf-8")

    @dp.materialized_view(
        name=nombre,
        comment=tabla.descripcion,
        schema=esquema.armar_ddl(nombre, tabla, DESTINO),
        table_properties=FECHAS_SIN_ZONA,
    )
    def calcular_tabla() -> DataFrame:
        return spark.sql(consulta)


publicar_bronze("lecturas", "bronze_lectura")
publicar_bronze("paradas", "bronze_parada")
publicar_bronze("control", "bronze_control")
for catalogo, texto in CATALOGOS.items():
    publicar_catalogo(catalogo, texto)


@dp.table(
    comment="Cada línea de lecturas interpretada, con la primera regla que incumple",
    table_properties=FECHAS_SIN_ZONA,
)
@dp.expect_all({nombre: f"NOT (Motivo <=> '{motivo}')" for nombre, motivo in REGLAS.items()})
def lectura_revisada() -> DataFrame:
    """Lecturas con sus tipos, su turno y el motivo de cuarentena."""
    return calidad.revisar_lecturas(
        spark.readStream.table("bronze_lectura"),
        spark.read.table("turno"),
        spark.read.table("equipo"),
    )


@dp.table(comment="Líneas que no pasan una regla de calidad, con su motivo")
def cuarentena() -> DataFrame:
    """La línea completa y la regla que incumple."""
    return calidad.apartar(spark.readStream.table("lectura_revisada"))


@dp.temporary_view()
def lectura_valida() -> DataFrame:
    """Lecturas que pasan las reglas, todavía con repetidas."""
    return spark.readStream.table("lectura_revisada").where("Motivo IS NULL")


dp.create_streaming_table(
    "lectura", comment="Una fila por equipo y hora de reloj", table_properties=FECHAS_SIN_ZONA
)
dp.create_auto_cdc_flow(
    target="lectura",
    source="lectura_valida",
    keys=["CodigoEquipo", "FechaHora"],
    sequence_by=F.col("Mensaje"),
    except_column_list=["Texto", "Archivo", "NombreArchivo", "Motivo"],
    stored_as_scd_type=1,
)


@dp.table(comment="Cada mensaje de parada interpretado", table_properties=FECHAS_SIN_ZONA)
def parada_mensaje() -> DataFrame:
    """Mensajes de parada con sus tipos y su turno."""
    return calidad.interpretar_paradas(
        spark.readStream.table("bronze_parada"), spark.read.table("turno")
    )


dp.create_streaming_table(
    "parada",
    comment="Una fila por parada, en su última versión",
    table_properties=FECHAS_SIN_ZONA,
)
dp.create_auto_cdc_flow(
    target="parada",
    source="parada_mensaje",
    keys=["IdParada"],
    sequence_by=F.col("Secuencia"),
    except_column_list=["NombreArchivo"],
    stored_as_scd_type=1,
)


@dp.table(comment="Lecturas que tomó cada equipo en cada hora, lleguen cuando lleguen")
def control() -> DataFrame:
    """El control de cada hora."""
    return calidad.interpretar_control(
        spark.readStream.table("bronze_control"), spark.read.table("turno")
    )


@dp.materialized_view(private=True, table_properties=FECHAS_SIN_ZONA)
def intervalo() -> DataFrame:
    """Tiempo seguido de cada equipo en la misma causa, zona y parada."""
    con_causa = estados.deducir_causa(
        spark.read.table("lectura"),
        spark.read.table("parada"),
        spark.read.table("equipo"),
        spark.read.table("causa"),
    )
    return estados.armar_intervalos(con_causa)


@dp.materialized_view(
    comment="Intervalos de estado de cada equipo", table_properties=FECHAS_SIN_ZONA
)
def estado() -> DataFrame:
    """Los intervalos con las claves del reporte."""
    return estados.armar_estado(
        spark.read.table("intervalo"), spark.read.table("equipo"), spark.read.table("causa")
    )


@dp.materialized_view(comment="Ciclos de cada camión", table_properties=FECHAS_SIN_ZONA)
def ciclo() -> DataFrame:
    """Un ciclo por cada periodo con la tolva llena."""
    return ciclos.armar_ciclos(
        spark.read.table("intervalo"),
        spark.read.table("turno"),
        spark.read.table("equipo"),
        spark.read.table("ruta"),
    )


for tabla_de_gold in esquema.CLAVES:
    publicar_gold(tabla_de_gold)
