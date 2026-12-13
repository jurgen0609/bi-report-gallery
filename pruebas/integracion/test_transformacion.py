"""Pruebas de dbt sobre el sector de muestra, en una copia temporal del proyecto.

Entradas  : ``transformacion/``, el generador de muestra y una carpeta temporal.
Salidas   : el gold se construye con los mismos bytes dos veces y una prueba rota frena.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from generadores.muestra.__main__ import SEMILLA, generar
from herramientas.construir_datos import RAIZ, armar_comando_dbt


@pytest.fixture
def copia(tmp_path: Path) -> Path:
    shutil.copytree(
        RAIZ / "transformacion",
        tmp_path / "transformacion",
        # Solo se genera la muestra: los modelos de los demás sectores no tendrían sus fuentes.
        ignore=shutil.ignore_patterns("target", "logs", "banca", "educacion", "mineria"),
    )
    generar(
        SEMILLA, tmp_path / "datos" / "muestra", tmp_path / "generadores/muestra/manifiesto.json"
    )
    (tmp_path / "gold" / "muestra").mkdir(parents=True)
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
    return {ruta.name: ruta.read_bytes() for ruta in (carpeta / "gold" / "muestra").iterdir()}


def test_dos_construcciones_dan_el_mismo_gold(copia: Path):
    primera = construir(copia)
    assert primera.returncode == 0, primera.stdout
    antes = leer_gold(copia)
    assert set(antes) == {"dim_fecha.parquet", "hecho_venta.parquet"}
    segunda = construir(copia)
    assert segunda.returncode == 0, segunda.stdout
    assert leer_gold(copia) == antes


def test_una_cifra_distinta_del_manifiesto_frena(copia: Path):
    manifiesto = copia / "generadores" / "muestra" / "manifiesto.json"
    texto = manifiesto.read_text(encoding="utf-8")
    manifiesto.write_text(texto.replace('"1000"', '"1001"'), encoding="utf-8")
    resultado = construir(copia)
    assert resultado.returncode != 0
    assert "FAIL 1 cifras_igual_al_manifiesto" in resultado.stdout


def test_una_prueba_singular_que_falla_frena(copia: Path):
    pruebas = copia / "transformacion" / "pruebas"
    pruebas.mkdir(exist_ok=True)
    (pruebas / "falla_a_proposito.sql").write_text("SELECT 1 AS Fila\n", encoding="utf-8")
    resultado = construir(copia)
    assert resultado.returncode != 0
    assert "FAIL 1 falla_a_proposito" in resultado.stdout
