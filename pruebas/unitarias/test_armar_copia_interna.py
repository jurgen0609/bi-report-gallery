"""Pruebas de la copia interna del modelo de Retención.

Entradas  : ``herramientas.armar_copia_interna``, el modelo público y el interno versionados y
            ``gold/dim_servicio.parquet``.
Salidas   : una prueba por lo versionado, por el origen, por las cuentas y por el PBIP de prueba.
"""

import shutil
import unicodedata
from collections import Counter
from pathlib import Path

import duckdb
import pytest

from herramientas.armar_copia_interna import (
    CARPETA_PBIP,
    JEFATURAS,
    MODELO_INTERNO,
    NOMBRE_MODELO_PUBLICO,
    OrigenSinCambiarError,
    armar_modelo,
    armar_pbip_prueba,
    listar_accesos,
)

MODELO_PUBLICO = CARPETA_PBIP / NOMBRE_MODELO_PUBLICO


def test_la_copia_versionada_es_la_que_se_genera():
    versionados = {
        ruta.relative_to(MODELO_INTERNO).as_posix(): ruta.read_bytes()
        for ruta in MODELO_INTERNO.rglob("*")
        if ruta.is_file() and ".pbi" not in ruta.parts
    }
    generados = {
        ruta: texto.encode("utf-8") for ruta, texto in armar_modelo(MODELO_PUBLICO).items()
    }
    assert sorted(versionados) == sorted(generados)
    assert [ruta for ruta in generados if generados[ruta] != versionados[ruta]] == []


def test_la_copia_lee_del_warehouse_con_los_parametros_vacios():
    archivos = armar_modelo(MODELO_PUBLICO)
    todo = "".join(archivos.values())
    assert "CarpetaGold" not in todo
    assert "Parquet" not in todo
    assert 'expression ServidorGold = "" meta' in archivos["definition/expressions.tmdl"]
    assert 'expression BaseGold = "" meta' in archivos["definition/expressions.tmdl"]
    plaza = archivos["definition/tables/Plaza.tmdl"]
    assert 'Item = "hecho_plaza"]}[Data],' in plaza
    # El paso propio de la tabla se conserva.
    assert "DiasEnteros = Table.TransformColumnTypes" in plaza


def test_una_particion_con_otro_origen_parquet_falla(tmp_path: Path):
    modelo = tmp_path / NOMBRE_MODELO_PUBLICO
    shutil.copytree(MODELO_PUBLICO, modelo, ignore=shutil.ignore_patterns(".pbi"))
    tabla = modelo / "definition" / "tables" / "Grupo.tmdl"
    texto = tabla.read_text(encoding="utf-8").replace("Fuente = Parquet", "Origen = Parquet")
    tabla.write_text(texto, encoding="utf-8", newline="\n")
    with pytest.raises(OrigenSinCambiarError, match="Grupo"):
        armar_modelo(modelo)


def test_cada_jefatura_lee_su_servicio_y_las_2_transversales_los_10():
    cuentas = Counter(cuenta for cuenta, _ in listar_accesos())
    assert len(listar_accesos()) == 30
    assert sorted(cuentas.values()) == [1] * 10 + [10, 10]
    assert "sin.acceso@example.com" not in cuentas


def test_cada_jefatura_lleva_el_nombre_de_su_servicio():
    ruta = CARPETA_PBIP.parent / "gold" / "dim_servicio.parquet"
    with duckdb.connect() as conexion:
        filas = conexion.read_parquet(str(ruta)).order("IdServicio").fetchall()
    nombres = [
        unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
        for nombre, _ in filas
    ]
    assert [nombre.lower().replace(" ", ".") for nombre in nombres] == list(JEFATURAS)


def test_el_pbip_de_prueba_lleva_el_rol_y_lee_los_parquet(tmp_path: Path):
    armar_pbip_prueba(tmp_path)
    definicion = tmp_path / NOMBRE_MODELO_PUBLICO / "definition"
    assert (definicion / "roles" / "Lector por servicio.tmdl").is_file()
    assert "CarpetaGold" in (definicion / "expressions.tmdl").read_text(encoding="utf-8")
    assert (tmp_path / "retencion-salud.pbip").is_file()


def test_el_pbip_de_prueba_no_se_escribe_dentro_del_repo():
    with pytest.raises(ValueError, match="fuera del repo"):
        armar_pbip_prueba(CARPETA_PBIP.parent / "prueba")
