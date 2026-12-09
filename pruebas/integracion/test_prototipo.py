"""Pruebas de los prototipos sobre el gold construido.

Entradas  : ``herramientas.extraer_prototipo``, ``datos/galeria.duckdb``, los ``datos.json``
            versionados y, en los reportes con ``porTurno``, el archivo de los otros turnos.
Salidas   : una prueba por reporte con prototipo: sus cifras cuadran y su datos.json se reproduce.
            Con ``porTurno``, además, la vista sombra da el turno de referencia igual que
            datos.json y el archivo de los otros turnos se reproduce.
"""

import json

import pytest

from herramientas.extraer_prototipo import (
    CARPETA_PROTOTIPO,
    CARPETA_REPORTES,
    RAIZ,
    abrir_base,
    correr_consulta,
    correr_por_turno,
    extraer,
    marcar_turno,
    nombre_original,
)

REPORTES = sorted(
    ruta.parents[2].name
    for ruta in (RAIZ / CARPETA_REPORTES).glob(f"*/{CARPETA_PROTOTIPO.as_posix()}/cuadre.json")
)


def leer_prototipo_json(reporte: str, archivo: str) -> dict:
    ruta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_PROTOTIPO / archivo
    return json.loads(ruta.read_text(encoding="utf-8"))


REPORTES_POR_TURNO = [
    reporte for reporte in REPORTES if "porTurno" in leer_prototipo_json(reporte, "cuadre.json")
]


@pytest.mark.parametrize("reporte", REPORTES)
def test_el_prototipo_cuadra_y_se_reproduce(reporte: str):
    contenido = extraer(RAIZ, reporte)
    assert all(entrada["cuadra"] for entrada in contenido["cuadre"])
    assert leer_prototipo_json(reporte, "datos.json") == contenido


@pytest.mark.parametrize("reporte", REPORTES_POR_TURNO)
def test_la_vista_sombra_reproduce_el_turno_de_referencia(reporte: str):
    configuracion = leer_prototipo_json(reporte, "cuadre.json")["porTurno"]
    datos = leer_prototipo_json(reporte, "datos.json")["consultas"]
    carpeta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_PROTOTIPO / "consultas"
    with abrir_base(RAIZ) as conexion:
        ((referencia,),) = conexion.execute(
            f"SELECT {configuracion['columna']} FROM {nombre_original(configuracion)} "  # noqa: S608
            f"WHERE {configuracion['marca']}"
        ).fetchall()
        marcar_turno(conexion, configuracion, referencia)
        for nombre in configuracion["consultas"]:
            assert correr_consulta(conexion, carpeta / f"{nombre}.sql") == datos[nombre]


@pytest.mark.parametrize("reporte", REPORTES_POR_TURNO)
def test_los_otros_turnos_se_reproducen(reporte: str):
    configuracion = leer_prototipo_json(reporte, "cuadre.json")["porTurno"]
    carpeta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_PROTOTIPO / "consultas"
    with abrir_base(RAIZ) as conexion:
        consultas = correr_por_turno(conexion, carpeta, configuracion)
    versionado = json.loads((RAIZ / configuracion["salida"]).read_text(encoding="utf-8"))
    assert versionado["consultas"] == consultas
