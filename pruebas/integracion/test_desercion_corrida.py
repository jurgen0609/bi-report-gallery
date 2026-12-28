"""Prueba la corrida completa del modelo sobre una base sintética.

Entradas  : ``ml.desercion`` y una base DuckDB temporal con alumnos sintéticos.
Salidas   : dos corridas dan los mismos bytes, las tablas tienen su grano y sus sumas, y una
            corrida con otras predicciones frena sin pisar las salidas. No lee datos reales.
"""

import json
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pytest

from ml.desercion import registro
from ml.desercion.__main__ import main
from pruebas.alumnos_sinteticos import CARRERAS, crear_alumnos

FILAS_ESPERADAS = {
    "prediccion": 885,
    "captura": 300,
    "calibracion": 10,
    "grupo": 12,
    "metrica": 129,
    "peso": 49,
    "variable": 26,
}


def crear_base(ruta: Path, alumnos: pa.Table) -> Path:
    carreras = pa.table({"CodigoCarrera": list(CARRERAS), "Carrera": list(CARRERAS.values())})
    with duckdb.connect(str(ruta)) as conexion:
        for nombre, tabla in (("stg_alumno", alumnos), ("educacion_dim_carrera", carreras)):
            conexion.register("origen", tabla)
            conexion.execute(f"CREATE TABLE {nombre} AS SELECT * FROM origen")  # noqa: S608
            conexion.unregister("origen")
    return ruta


def armar_argumentos(carpeta: Path, base: Path, etapa: str = "completa") -> list[str]:
    return [
        "--etapa", etapa,
        "--base", str(base),
        "--salida", str(carpeta / "modelo"),
        "--manifiesto", str(carpeta / "manifiesto.json"),
        "--registro", str(carpeta / "registro_prueba.json"),
    ]  # fmt: skip


def leer_salidas(carpeta: Path) -> dict[str, bytes]:
    rutas = [*sorted((carpeta / "modelo").glob("*.parquet")), carpeta / "manifiesto.json"]
    return {ruta.name: ruta.read_bytes() for ruta in rutas}


@pytest.fixture(scope="module")
def corrida(tmp_path_factory) -> tuple[Path, Path]:
    carpeta = tmp_path_factory.mktemp("desercion")
    base = crear_base(carpeta / "sintetica.duckdb", crear_alumnos())
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(registro, "leer_commit", lambda _raiz: "sintetico")
        assert main(armar_argumentos(carpeta, base)) == 0
    return carpeta, base


def test_las_tablas_tienen_su_grano_y_sus_sumas(corrida):
    carpeta, _ = corrida
    tablas = {r.stem: pq.read_table(r) for r in (carpeta / "modelo").glob("*.parquet")}
    for nombre, filas in FILAS_ESPERADAS.items():
        assert tablas[nombre].num_rows == filas, nombre
    assert tablas["razon"].num_rows <= 885 * 3

    prediccion = tablas["prediccion"]
    assert pc.sum(prediccion["EnCapacidad"]).as_py() == 133
    assert pc.sum(prediccion["EnCapacidadRegla"]).as_py() == 133
    assert pc.sum(tablas["calibracion"]["Alumnos"]).as_py() == 885

    grupos = tablas["grupo"].to_pylist()
    for rasgo in {fila["Rasgo"] for fila in grupos}:
        assert sum(f["Alumnos"] for f in grupos if f["Rasgo"] == rasgo) == 885, rasgo

    captura = tablas["captura"].to_pylist()
    metricas = {
        (f["Modelo"], f["Metrica"], f["Muestra"]): f["Valor"]
        for f in tablas["metrica"].to_pylist()
    }
    assert ("boosting", "K1", "prueba") not in metricas
    assert ("regla", "K5", "prueba") not in metricas
    for metodo, modelo in (("modelo", "logística"), ("regla", "regla"), ("azar", "azar")):
        filas = {f["Percentil"]: f for f in captura if f["Metodo"] == metodo}
        assert float(filas[100]["Recall"]) == 1.0
        assert filas[15]["Contactados"] == 133
        assert filas[15]["Recall"] == metricas[(modelo, "K2", "prueba")]

    manifiesto = json.loads((carpeta / "manifiesto.json").read_text("utf-8"))
    probabilidades = [f["Probabilidad"] for f in prediccion.to_pylist() if f["EnCapacidad"]]
    assert manifiesto["totales"]["c13_abandono_esperado"]["valor"] == str(sum(probabilidades))
    assert manifiesto["totales"]["c05_prueba"]["valor"] == "885"


def test_dos_corridas_dan_los_mismos_bytes_y_el_registro_no_se_reescribe(corrida):
    carpeta, base = corrida
    antes = leer_salidas(carpeta)
    registrado = (carpeta / "registro_prueba.json").read_bytes()
    assert main(armar_argumentos(carpeta, base)) == 0
    assert leer_salidas(carpeta) == antes
    assert (carpeta / "registro_prueba.json").read_bytes() == registrado


def test_otras_predicciones_frenan_sin_pisar_las_salidas(corrida, tmp_path):
    carpeta, _ = corrida
    antes = leer_salidas(carpeta)
    otra = crear_base(tmp_path / "otra.duckdb", crear_alumnos(semilla=8))
    assert main(armar_argumentos(carpeta, otra)) == 1
    assert leer_salidas(carpeta) == antes


def test_la_etapa_de_validacion_no_escribe_nada(corrida, tmp_path):
    _, base = corrida
    assert main(armar_argumentos(tmp_path, base, etapa="validacion")) == 0
    assert list(tmp_path.iterdir()) == []
