"""Pruebas de las transformaciones de Producción de mina en Spark, sin Databricks.

Entradas  : el origen que genera la corrida y el gold versionado del reporte. La variable
            ``MINA_TURNOS=todos`` usa los 27 turnos; sin ella, tres.
Salidas   : silver igual a la simulación y gold igual al versionado, con sus tipos; los
            controles cuadran, el diccionario describe el gold y la exportación lo conserva.
"""

import os
from collections import Counter
from pathlib import Path

import calidad
import ciclos
import conciliacion
import esquema
import estados
import exportacion
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pytest
from pyspark import StorageLevel
from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F  # noqa: N812

from generadores.mineria.__main__ import main as generar_mina
from generadores.mineria.referencia import Reconstruccion

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATABRICKS = RAIZ / "reportes" / "operaciones-mineria" / "databricks"
CARPETA_GOLD_VERSIONADO = RAIZ / "reportes" / "operaciones-mineria" / "gold"
RUTA_DICCIONARIO = RAIZ / "docs" / "diccionario" / "mineria.md"
# El turno inicial, con su guion; el de la hora tardía del 29/09; y el primero del período.
TURNOS_DE_PRUEBA = ("2026-09-17_A", "2026-09-29_B", "2026-09-30_A")
CATALOGOS = (
    "turno",
    "hora",
    "equipo",
    "categoria",
    "causa",
    "destino",
    "regla",
    "plan_hora",
    "ruta",
)
# En el orden en que unas consultas leen a las otras.
TABLAS_GOLD = tuple(esquema.CLAVES)
# Salen de las lecturas, así que solo tienen los turnos procesados.
DE_LAS_LECTURAS = (
    "hecho_ciclo",
    "hecho_estado",
    "hecho_tiempo_hora",
    "hecho_estado_corte",
    "hecho_accion",
)


@pytest.fixture(scope="module")
def mina(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Carpeta con la simulación y su origen, generados en la corrida."""
    carpeta = tmp_path_factory.mktemp("mina")
    generar_mina(["--salida", str(carpeta), "--manifiesto", str(carpeta / "manifiesto.json")])
    return carpeta


@pytest.fixture(scope="module")
def carpetas_de_turno(mina: Path) -> list[str]:
    todas = sorted(ruta.name for ruta in (mina / "origen" / "lecturas").iterdir())
    return todas if os.environ.get("MINA_TURNOS") == "todos" else list(TURNOS_DE_PRUEBA)


def leer_lineas(spark: SparkSession, carpeta: Path, turnos: list[str]) -> DataFrame:
    rutas = [str(carpeta / turno) for turno in turnos]
    return spark.read.text(rutas).select(
        F.col("value").alias("Texto"), F.col("_metadata.file_path").alias("Archivo")
    )


@pytest.fixture(scope="module")
def catalogos(spark: SparkSession, mina: Path) -> dict[str, DataFrame]:
    carpeta = mina / "origen" / "catalogos"
    return {tabla: spark.read.parquet(str(carpeta / f"{tabla}.parquet")) for tabla in CATALOGOS}


@pytest.fixture(scope="module")
def revisado(
    spark: SparkSession, mina: Path, carpetas_de_turno: list[str], catalogos: dict
) -> tuple[DataFrame, DataFrame]:
    origen = mina / "origen"
    lecturas = calidad.revisar_lecturas(
        leer_lineas(spark, origen / "lecturas", carpetas_de_turno),
        catalogos["turno"],
        catalogos["equipo"],
    ).persist(StorageLevel.DISK_ONLY)
    mensajes = calidad.interpretar_paradas(
        leer_lineas(spark, origen / "paradas", carpetas_de_turno), catalogos["turno"]
    ).persist()
    return lecturas, mensajes


@pytest.fixture(scope="module")
def silver(revisado: tuple, catalogos: dict) -> dict[str, DataFrame]:
    lecturas, mensajes = revisado
    equipos, causas = catalogos["equipo"], catalogos["causa"]
    con_causa = estados.deducir_causa(
        calidad.depurar_lecturas(lecturas), calidad.depurar_paradas(mensajes), equipos, causas
    )
    intervalos = estados.armar_intervalos(con_causa).persist()
    return {
        "estado": estados.armar_estado(intervalos, equipos, causas).persist(),
        "ciclo": ciclos.armar_ciclos(
            intervalos, catalogos["turno"], equipos, catalogos["ruta"]
        ).persist(),
    }


@pytest.fixture(scope="module")
def gold(spark: SparkSession, silver: dict, catalogos: dict) -> dict[str, DataFrame]:
    for nombre, tabla in {**catalogos, **silver}.items():
        tabla.createOrReplaceTempView(nombre)
    tablas = {}
    for nombre in TABLAS_GOLD:
        consulta = (CARPETA_DATABRICKS / "gold" / f"{nombre}.sql").read_text(encoding="utf-8")
        tablas[nombre] = spark.sql(consulta).persist()
        tablas[nombre].createOrReplaceTempView(nombre)
    return tablas


def listar_tipos(tabla: pa.Table) -> list[tuple[str, str]]:
    # Spark guarda las fechas en microsegundos y el generador en milisegundos.
    return [(campo.name, str(campo.type).replace("[ms]", "[us]")) for campo in tabla.schema]


def ordenar(tabla: pa.Table) -> list[tuple]:
    filas = zip(*(columna.to_pylist() for columna in tabla.columns), strict=True)
    return sorted(filas, key=repr)


def leer_turnos(ruta: Path, carpetas_de_turno: list[str], mina: Path) -> pa.Table:
    """Lee un Parquet y deja solo los turnos que la corrida procesó."""
    turnos = pq.read_table(mina / "turno.parquet").to_pylist()
    ids = [
        t["IdTurno"] for t in turnos if f"{t['Fecha']:%Y-%m-%d}_{t['Letra']}" in carpetas_de_turno
    ]
    tabla = pq.read_table(ruta)
    return tabla.filter(pc.is_in(tabla["IdTurno"], pa.array(ids, pa.int8())))


@pytest.mark.parametrize("nombre", ["estado", "ciclo"])
def test_silver_es_igual_a_la_simulacion(
    silver: dict, mina: Path, carpetas_de_turno: list[str], nombre: str
):
    obtenido = silver[nombre].toArrow()
    esperado = leer_turnos(mina / f"{nombre}.parquet", carpetas_de_turno, mina)
    assert listar_tipos(obtenido) == listar_tipos(esperado)
    assert ordenar(obtenido) == ordenar(esperado)


@pytest.mark.parametrize("nombre", TABLAS_GOLD)
def test_gold_es_igual_al_versionado(
    gold: dict, mina: Path, carpetas_de_turno: list[str], nombre: str
):
    ruta = CARPETA_GOLD_VERSIONADO / f"{nombre}.parquet"
    assert ruta.is_file(), "Falta el gold versionado de la mina"
    esperado = (
        leer_turnos(ruta, carpetas_de_turno, mina)
        if nombre in DE_LAS_LECTURAS
        else pq.read_table(ruta)
    )
    obtenido = gold[nombre].toArrow()
    assert listar_tipos(obtenido) == listar_tipos(esperado)
    assert ordenar(obtenido) == ordenar(esperado)


def test_no_queda_una_consulta_de_gold_sin_probar():
    archivos = {ruta.stem for ruta in (CARPETA_DATABRICKS / "gold").glob("*.sql")}
    assert archivos == set(TABLAS_GOLD)


def test_cuenta_los_mismos_errores_que_la_referencia(
    revisado: tuple, mina: Path, carpetas_de_turno: list[str]
):
    referencia = Reconstruccion(mina / "origen")
    for turno in referencia.turnos:
        if turno.carpeta in carpetas_de_turno:
            referencia.procesar(turno)
    obtenidas = Counter(calidad.contar_errores(*revisado))
    esperadas = Counter(
        {nombre: referencia.cuentas[nombre] for nombre in obtenidas | referencia.cuentas}
    )
    for total in ("lecturas", "aceptadas", "control", "mensajes_parada", "paradas"):
        del esperadas[total]
    assert +obtenidas == +esperadas


def test_la_cuarentena_sale_por_la_primera_regla_que_incumple(
    spark: SparkSession, catalogos: dict
):
    ruta = "file:/origen/lecturas/2026-09-30_A/hora_01.json.gz"
    linea = (
        '{{"CodigoEquipo":"{}","Mensaje":1,"FechaHora":"{}","Zona":"Rampa 1",'
        '"EnPosicion":false,"CargaUtilT":{}}}'
    )
    casos = [
        (linea.format("C-01", "2026-09-30T07:00:00", 228), None),
        (linea.format("C-31", "2026-10-01T07:00:00", 999), "equipo_desconocido"),
        (linea.format("C-01", "2026-10-01T07:00:00", 999), "reloj"),
        (linea.format("C-01", "2026-09-30T07:00:00", -40), "carga_imposible"),
        (linea.format("C-01", "2026-09-30T07:00:00", 228)[:40], "ilegible"),
    ]
    lineas = spark.createDataFrame(
        [(texto, ruta) for texto, _ in casos], "Texto STRING, Archivo STRING"
    )
    revisadas = calidad.revisar_lecturas(lineas, catalogos["turno"], catalogos["equipo"])
    motivos = {fila["Texto"]: fila["Motivo"] for fila in revisadas.collect()}
    assert motivos == dict(casos)


@pytest.fixture(scope="module")
def cargado(
    spark: SparkSession,
    mina: Path,
    carpetas_de_turno: list[str],
    catalogos: dict,
    revisado: tuple,
    silver: dict,
    gold: dict,
) -> dict[str, DataFrame]:
    """Las tablas que la conciliación lee del pipeline."""
    lecturas, mensajes = revisado
    origen = mina / "origen"
    control = calidad.interpretar_control(
        leer_lineas(spark, origen / "control", carpetas_de_turno), catalogos["turno"]
    )
    return {
        "bronze_lectura": leer_lineas(spark, origen / "lecturas", carpetas_de_turno),
        "lectura_revisada": lecturas,
        "lectura": calidad.depurar_lecturas(lecturas).persist(StorageLevel.DISK_ONLY),
        "parada_mensaje": mensajes,
        "control": control.persist(),
        "ciclo": silver["ciclo"],
        **gold,
    }


def test_la_conciliacion_cuadra(cargado: dict):
    controles = conciliacion.conciliar(cargado)
    assert [c for c in controles if c[1] not in (None, c[2])] == []


def test_un_turno_sin_su_reenvio_queda_incompleto(cargado: dict):
    # El 29/09 B tiene una hora sin cobertura, que solo llega en el reenvío.
    tardio = (F.col("IdTurno") == 26) & (F.col("NombreArchivo") == "reenvio")
    a_tiempo = cargado["lectura_revisada"].where(~tardio)
    incompletos = conciliacion.buscar_turnos_incompletos(
        calidad.depurar_lecturas(a_tiempo), cargado["control"], cargado["parada_mensaje"]
    )
    assert [fila["IdTurno"] for fila in incompletos.collect()] == [26]


def test_una_parada_sin_apertura_deja_el_turno_incompleto(cargado: dict):
    mensajes = cargado["parada_mensaje"]
    primera = mensajes.where("IdTurno = 27").agg(F.min("IdParada")).first()[0]
    sin_apertura = mensajes.where((F.col("IdParada") != primera) | (F.col("Secuencia") != 1))
    incompletos = conciliacion.buscar_turnos_incompletos(
        cargado["lectura"], cargado["control"], sin_apertura
    )
    assert [fila["IdTurno"] for fila in incompletos.collect()] == [27]


def test_el_diccionario_describe_el_gold_con_sus_tipos(gold: dict):
    diccionario = esquema.leer_diccionario(RUTA_DICCIONARIO.read_text(encoding="utf-8"))
    for nombre, tabla in gold.items():
        escritas = [(c.nombre, c.tipo) for c in diccionario[nombre].columnas]
        reales = [(c.name, c.dataType.simpleString().upper()) for c in tabla.schema]
        assert escritas == reales, nombre
        assert diccionario[nombre].descripcion, nombre
        assert f"CONSTRAINT pk_{nombre} " in esquema.armar_ddl(nombre, diccionario[nombre], "c.e")


def test_la_exportacion_conserva_filas_y_tipos(gold: dict, tmp_path: Path):
    exportacion.exportar(gold, tmp_path)
    for nombre, tabla in gold.items():
        escrita = pq.read_table(tmp_path / f"{nombre}.parquet")
        leida = tabla.toArrow()
        assert listar_tipos(escrita) == listar_tipos(leida), nombre
        assert ordenar(escrita) == ordenar(leida), nombre
