"""Pruebas de las cifras de referencia sobre el gold construido.

Entradas  : ``herramientas.extraer_referencia``, ``datos/galeria.duckdb`` o el gold versionado,
            los ``datos.json`` y, en los reportes con ``porTurno``, el archivo de los otros turnos.
Salidas   : una prueba por reporte con referencia: sus cifras cuadran y su datos.json se reproduce.
            Con ``porTurno``, además, la vista sombra da el turno de referencia igual que
            datos.json y el archivo de los otros turnos se reproduce.
"""

import json

import pytest

from herramientas.extraer_referencia import (
    CARPETA_REFERENCIA,
    CARPETA_REPORTES,
    RAIZ,
    abrir_fuente,
    correr_consulta,
    correr_por_turno,
    extraer,
    marcar_turno,
    nombre_original,
)

REPORTES = sorted(
    ruta.parents[2].name
    for ruta in (RAIZ / CARPETA_REPORTES).glob(f"*/{CARPETA_REFERENCIA.as_posix()}/cuadre.json")
)


def leer_referencia_json(reporte: str, archivo: str) -> dict:
    ruta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_REFERENCIA / archivo
    return json.loads(ruta.read_text(encoding="utf-8"))


REPORTES_POR_TURNO = [
    reporte for reporte in REPORTES if "porTurno" in leer_referencia_json(reporte, "cuadre.json")
]


@pytest.mark.parametrize("reporte", REPORTES)
def test_la_referencia_cuadra_y_se_reproduce(reporte: str):
    contenido = extraer(RAIZ, reporte)
    assert all(entrada["cuadra"] for entrada in contenido["cuadre"])
    assert leer_referencia_json(reporte, "datos.json") == contenido


@pytest.mark.parametrize("reporte", REPORTES_POR_TURNO)
def test_la_vista_sombra_reproduce_el_turno_de_referencia(reporte: str):
    cuadre = leer_referencia_json(reporte, "cuadre.json")
    configuracion = cuadre["porTurno"]
    datos = leer_referencia_json(reporte, "datos.json")["consultas"]
    carpeta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_REFERENCIA / "consultas"
    with abrir_fuente(RAIZ, cuadre) as conexion:
        ((referencia,),) = conexion.execute(
            f"SELECT {configuracion['columna']} FROM {nombre_original(configuracion)} "  # noqa: S608
            f"WHERE {configuracion['marca']}"
        ).fetchall()
        marcar_turno(conexion, configuracion, referencia)
        for nombre in configuracion["consultas"]:
            assert correr_consulta(conexion, carpeta / f"{nombre}.sql") == datos[nombre]


@pytest.mark.parametrize("reporte", REPORTES_POR_TURNO)
def test_los_otros_turnos_se_reproducen(reporte: str):
    cuadre = leer_referencia_json(reporte, "cuadre.json")
    configuracion = cuadre["porTurno"]
    carpeta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_REFERENCIA / "consultas"
    with abrir_fuente(RAIZ, cuadre) as conexion:
        consultas = correr_por_turno(conexion, carpeta, configuracion)
    versionado = json.loads((RAIZ / configuracion["salida"]).read_text(encoding="utf-8"))
    assert versionado["consultas"] == consultas
