"""Pruebas del raw y de dbt del sector educación, en una copia temporal del proyecto.

Entradas  : ``transformacion/``, el generador de educación y la copia verificada de UCI en
            ``datos/educacion/origen`` (la deja ``herramientas.construir_datos``).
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
from herramientas.construir_datos import RAIZ, armar_comando_dbt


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


def test_dos_corridas_dan_los_mismos_bytes(copia: Path):
    gold = copia / "gold" / "educacion" / "dim_carrera.parquet"
    raw = generar_en(copia)
    primera = construir(copia)
    assert primera.returncode == 0, primera.stdout
    antes = gold.read_bytes()
    assert generar_en(copia) == raw
    segunda = construir(copia)
    assert segunda.returncode == 0, segunda.stdout
    assert gold.read_bytes() == antes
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
