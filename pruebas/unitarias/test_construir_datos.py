"""Pruebas de las huellas del gold y de los archivos que el gate exige reproducir.

Entradas  : ``herramientas.construir_datos`` y ``herramientas.gate_qa`` sobre un repo temporal.
Salidas   : una prueba por regla.
"""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from herramientas.construir_datos import RAIZ, escribir_huellas, listar_comandos
from herramientas.gate_qa import leer_reproducibles


def armar_repo(raiz: Path, filas: list[int]) -> None:
    (raiz / "transformacion" / "modelos" / "ventas").mkdir(parents=True, exist_ok=True)
    (raiz / "gold" / "ventas").mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table({"Id": filas}), raiz / "gold" / "ventas" / "hecho.parquet")


def test_la_huella_anota_filas_y_sha256_de_cada_parquet(tmp_path: Path):
    armar_repo(tmp_path, [1, 2, 3])
    escribir_huellas(tmp_path)
    huella = json.loads((tmp_path / "transformacion/huellas/ventas.json").read_text("utf-8"))
    assert huella["carpeta"] == "ventas"
    assert [(a["nombre"], a["filas"], len(a["sha256"])) for a in huella["archivos"]] == [
        ("hecho.parquet", 3, 64)
    ]


def test_un_gold_distinto_cambia_la_huella_que_exige_el_gate(tmp_path: Path):
    armar_repo(tmp_path, [1, 2, 3])
    escribir_huellas(tmp_path)
    antes = leer_reproducibles(tmp_path)
    armar_repo(tmp_path, [1, 2, 4])
    escribir_huellas(tmp_path)
    assert leer_reproducibles(tmp_path) != antes


def test_el_modelo_corre_entre_sus_fuentes_y_el_gold():
    comandos = [" ".join(comando) for comando in listar_comandos(RAIZ)]
    modelo = next(i for i, comando in enumerate(comandos) if "ml.desercion" in comando)
    assert comandos[modelo - 1].endswith("--select stg_alumno educacion_dim_carrera")
    assert " build " in comandos[modelo + 1]
