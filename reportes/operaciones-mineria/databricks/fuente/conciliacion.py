"""Concilia lo recibido con lo publicado; si algo no cuadra, no se exporta.

Entradas  : el catálogo y esquema, como argumento, y sus tablas de bronze, silver y gold.
Salidas   : la tabla ``conciliacion``; una fila por control, con lo esperado y lo obtenido. Los
            errores de la spec se cuentan sin valor esperado.
Ejecución : segunda tarea del job de carga; falla si un control no cuadra o hay un turno
            incompleto.
"""

import logging
import sys
from functools import reduce

import calidad
import esquema
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: N812

TABLAS = (
    "bronze_lectura",
    "lectura_revisada",
    "lectura",
    "parada_mensaje",
    "control",
    "ciclo",
    *esquema.CLAVES,
)
MINUTOS_POR_HORA = 60

logger = logging.getLogger(__name__)


def buscar_turnos_incompletos(
    lectura: DataFrame, control: DataFrame, mensajes: DataFrame
) -> DataFrame:
    """Busca los turnos a los que les falta una lectura del control o un mensaje de parada.

    Args:
        lectura: las lecturas aceptadas.
        control: las lecturas que tomó cada equipo por hora.
        mensajes: todos los mensajes de parada.

    Returns:
        Los ``IdTurno`` incompletos.
    """
    claves = ["IdTurno", "HoraTurno", "CodigoEquipo"]
    recibidas = lectura.withColumn("HoraTurno", calidad.numerar_hora()).groupBy(*claves).count()
    sin_lecturas = (
        control.join(recibidas, claves, "left")
        .where(F.coalesce("count", F.lit(0)) < F.col("Lecturas"))
        .select("IdTurno")
    )
    # Las secuencias de una parada van de 1 a la última, sin saltos.
    sin_mensajes = (
        mensajes.groupBy("IdTurno", "IdParada")
        .agg(F.count_distinct("Secuencia").alias("Recibidas"), F.max("Secuencia").alias("Ultima"))
        .where("Recibidas < Ultima")
        .select("IdTurno")
    )
    return sin_lecturas.union(sin_mensajes).distinct()


def contar_equipos_sin_su_tiempo(
    hecho_estado: DataFrame, control: DataFrame, equipos: DataFrame
) -> int:
    """Cuenta los equipos y turnos cuyos minutos no suman las horas recibidas.

    Args:
        hecho_estado: los intervalos publicados.
        control: las lecturas que tomó cada equipo por hora.
        equipos: la dimensión de equipos.

    Returns:
        La cantidad de pares de turno y equipo que no cuadran.
    """
    claves = ["IdTurno", "IdEquipo"]
    esperados = (
        control.join(equipos.select("CodigoEquipo", "IdEquipo"), "CodigoEquipo")
        .groupBy(*claves)
        .agg((F.count_distinct("HoraTurno") * MINUTOS_POR_HORA).alias("Esperados"))
    )
    sumados = hecho_estado.groupBy(*claves).agg(F.sum("Minutos").alias("Sumados"))
    return esperados.join(sumados, claves, "full").where("NOT (Esperados <=> Sumados)").count()


def contar_toneladas_distintas(hecho_ciclo: DataFrame, ciclo: DataFrame) -> int:
    """Cuenta los turnos, palas y destinos cuyas toneladas cambian de silver a gold."""
    claves = ["IdTurno", "IdPala", "IdDestino"]
    publicadas = hecho_ciclo.groupBy(*claves).agg(F.sum("Toneladas").alias("Publicadas"))
    armadas = ciclo.groupBy(*claves).agg(F.sum("Toneladas").alias("Armadas"))
    return publicadas.join(armadas, claves, "full").where("NOT (Publicadas <=> Armadas)").count()


def contar_claves_malas(tablas: dict[str, DataFrame]) -> int:
    """Cuenta las filas de gold con la clave repetida o vacía."""
    total = 0
    for nombre, clave in esquema.CLAVES.items():
        tabla = tablas[nombre]
        vacia = reduce(lambda a, b: a | b, [F.col(columna).isNull() for columna in clave])
        total += tabla.where(vacia).count()
        total += tabla.count() - tabla.select(*clave).distinct().count()
    return total


def contar_claves_huerfanas(tablas: dict[str, DataFrame]) -> int:
    """Cuenta las filas de gold que apuntan a una clave que no está en su dimensión."""
    total = 0
    for nombre in esquema.CLAVES:
        tabla = tablas[nombre]
        for columna, dimension in esquema.FORANEAS.items():
            if dimension == nombre or columna not in tabla.columns:
                continue
            existentes = tablas[dimension].select(
                F.col(esquema.CLAVES[dimension][0]).alias(columna)
            )
            total += (
                tabla.where(F.col(columna).isNotNull())
                .join(existentes, columna, "left_anti")
                .count()
            )
    return total


def conciliar(tablas: dict[str, DataFrame]) -> list[tuple[str, int | None, int]]:
    """Mide cada control de la carga.

    Args:
        tablas: las tablas de ``TABLAS``, por su nombre.

    Returns:
        El nombre de cada control, su valor esperado, si lo tiene, y el obtenido.
    """
    errores = calidad.contar_errores(tablas["lectura_revisada"], tablas["parada_mensaje"])
    recibidas = tablas["bronze_lectura"].count()
    aceptadas = tablas["lectura"].count()
    cuarentena = tablas["lectura_revisada"].where("Motivo IS NOT NULL").count()
    enviadas = tablas["control"].agg(F.sum("Lecturas")).first()[0]
    incompletos = buscar_turnos_incompletos(
        tablas["lectura"], tablas["control"], tablas["parada_mensaje"]
    )
    sin_destino = recibidas - aceptadas - cuarentena - errores.get("repetida", 0)
    return [
        ("lecturas_recibidas", None, recibidas),
        ("lecturas_en_cuarentena", None, cuarentena),
        ("lecturas_aceptadas", enviadas, aceptadas),
        ("lecturas_sin_destino", 0, sin_destino),
        ("turnos_incompletos", 0, incompletos.count()),
        (
            "equipos_sin_su_tiempo",
            0,
            contar_equipos_sin_su_tiempo(
                tablas["hecho_estado"], tablas["control"], tablas["dim_equipo"]
            ),
        ),
        (
            "toneladas_distintas",
            0,
            contar_toneladas_distintas(tablas["hecho_ciclo"], tablas["ciclo"]),
        ),
        ("claves_repetidas_o_vacias", 0, contar_claves_malas(tablas)),
        ("claves_sin_dimension", 0, contar_claves_huerfanas(tablas)),
        *((f"error_{nombre}", None, cuenta) for nombre, cuenta in sorted(errores.items())),
    ]


def main() -> None:
    """Punto de entrada: concilia la carga, guarda el resultado y falla si algo no cuadra.

    Raises:
        RuntimeError: un control no dio su valor esperado.
    """
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    spark = SparkSession.builder.getOrCreate()
    destino = sys.argv[1]
    controles = conciliar({nombre: spark.table(f"{destino}.{nombre}") for nombre in TABLAS})
    (
        spark.createDataFrame(controles, "Control STRING, Esperado BIGINT, Obtenido BIGINT")
        .write.mode("overwrite")
        .saveAsTable(f"{destino}.conciliacion")
    )
    for nombre, esperado, obtenido in controles:
        logger.info("Control %s: esperado %s, obtenido %s", nombre, esperado, obtenido)
    fallidos = [n for n, esperado, obtenido in controles if esperado not in (None, obtenido)]
    if fallidos:
        raise RuntimeError(f"No se exporta, controles sin cuadrar: {', '.join(fallidos)}")


if __name__ == "__main__":
    main()
