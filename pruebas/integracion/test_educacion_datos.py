"""Pruebas del raw y de dbt del sector educación, en una copia temporal del proyecto.

Entradas  : ``transformacion/``, el generador de educación, la copia verificada de UCI en
            ``datos/educacion/origen`` y las salidas del modelo en ``datos/educacion/modelo`` con
            su manifiesto (las deja ``herramientas.construir_datos``).
Salidas   : dos corridas dan los mismos bytes y un resultado alterado frena.
"""

import shutil
import subprocess
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import pytest

from generadores.educacion.__main__ import CARPETA_ORIGEN, generar
from herramientas.construir_datos import MANIFIESTO_MODELO, RAIZ, armar_comando_dbt


def generar_en(carpeta: Path) -> dict[str, bytes]:
    datos = carpeta / "datos" / "educacion"
    manifiesto = carpeta / "generadores" / "educacion" / "manifiesto.json"
    generar(datos, manifiesto, CARPETA_ORIGEN)
    return {ruta.name: ruta.read_bytes() for ruta in (datos / "alumno.parquet", manifiesto)}


@pytest.fixture
def copia(tmp_path: Path) -> Path:
    shutil.copytree(
        RAIZ / "transformacion",
        tmp_path / "transformacion",
        # Solo se genera educación: los modelos de los demás sectores no tendrían sus fuentes.
        ignore=shutil.ignore_patterns("target", "logs", "banca", "mineria", "muestra"),
    )
    generar_en(tmp_path)
    # Los marts leen lo que entregó el modelo y se cuadran contra su manifiesto.
    shutil.copytree(
        RAIZ / "datos" / "educacion" / "modelo", tmp_path / "datos" / "educacion" / "modelo"
    )
    (tmp_path / "ml" / "desercion").mkdir(parents=True)
    shutil.copy(RAIZ / MANIFIESTO_MODELO, tmp_path / MANIFIESTO_MODELO)
    (tmp_path / "gold" / "educacion").mkdir(parents=True)
    return tmp_path


def construir(carpeta: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        armar_comando_dbt("build"),
        cwd=carpeta,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def leer_gold(carpeta: Path) -> dict[str, bytes]:
    return {ruta.name: ruta.read_bytes() for ruta in carpeta.glob("*.parquet")}


def test_dos_corridas_dan_los_mismos_bytes(copia: Path):
    gold = copia / "gold" / "educacion"
    raw = generar_en(copia)
    primera = construir(copia)
    assert primera.returncode == 0, primera.stdout
    antes = leer_gold(gold)
    assert len(antes) == 11
    assert generar_en(copia) == raw
    segunda = construir(copia)
    assert segunda.returncode == 0, segunda.stdout
    assert leer_gold(gold) == antes
    assert pq.read_metadata(copia / "datos" / "educacion" / "alumno.parquet").num_rows == 4424


def test_un_resultado_alterado_frena_en_las_cifras_firmadas(copia: Path):
    ruta = copia / "datos" / "educacion" / "alumno.parquet"
    tabla = pq.read_table(ruta)
    primero = tabla["Fila"].combine_chunks()[0]
    # La primera fila es un abandono: pasa a egresado.
    assert tabla["Target"].combine_chunks()[0].as_py() == "Dropout"
    alterado = pc.if_else(pc.equal(tabla["Fila"], primero), pa.scalar("Graduate"), tabla["Target"])
    pq.write_table(tabla.set_column(tabla.column_names.index("Target"), "Target", alterado), ruta)

    resultado = construir(copia)

    assert resultado.returncode != 0
    # Cambian 4 cifras: egresados, abandonos, abandona y no abandona.
    assert "FAIL 4 educacion_cifras_firmadas" in resultado.stdout, resultado.stdout


def test_un_abandono_esperado_distinto_frena(copia: Path):
    manifiesto = copia / MANIFIESTO_MODELO
    texto = manifiesto.read_text(encoding="utf-8")
    assert texto.count('"128.8157"') == 1
    manifiesto.write_text(texto.replace('"128.8157"', '"128.8158"'), encoding="utf-8")

    resultado = construir(copia)

    assert resultado.returncode != 0
    assert "FAIL 1 cifras_igual_al_manifiesto" in resultado.stdout, resultado.stdout


def test_un_decil_con_un_alumno_menos_frena_en_las_sumas_del_gold(copia: Path):
    ruta = copia / "datos" / "educacion" / "modelo" / "calibracion.parquet"
    tabla = pq.read_table(ruta)
    alumnos = tabla["Alumnos"].combine_chunks()
    assert alumnos[0].as_py() == 89
    alterados = pc.if_else(pc.equal(tabla["Decil"], 1), pa.scalar(88, pa.int32()), alumnos)
    posicion = tabla.column_names.index("Alumnos")
    pq.write_table(tabla.set_column(posicion, "Alumnos", alterados), ruta)

    resultado = construir(copia)

    assert resultado.returncode != 0
    # Fallan la suma de los deciles y el decil 1.
    assert "FAIL 2 educacion_c12_sumas_del_gold" in resultado.stdout, resultado.stdout
