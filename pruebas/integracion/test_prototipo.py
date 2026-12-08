"""Pruebas de los prototipos sobre el gold construido.

Entradas  : ``herramientas.extraer_prototipo``, ``datos/galeria.duckdb`` y los ``datos.json``
            versionados.
Salidas   : una prueba por reporte con prototipo: sus cifras cuadran y su datos.json se reproduce.
"""

import json

import pytest

from herramientas.extraer_prototipo import (
    CARPETA_PROTOTIPO,
    CARPETA_REPORTES,
    RAIZ,
    extraer,
)

REPORTES = sorted(
    ruta.parents[2].name
    for ruta in (RAIZ / CARPETA_REPORTES).glob(f"*/{CARPETA_PROTOTIPO.as_posix()}/cuadre.json")
)


@pytest.mark.parametrize("reporte", REPORTES)
def test_el_prototipo_cuadra_y_se_reproduce(reporte: str):
    contenido = extraer(RAIZ, reporte)
    assert all(entrada["cuadra"] for entrada in contenido["cuadre"])
    ruta = RAIZ / CARPETA_REPORTES / reporte / CARPETA_PROTOTIPO / "datos.json"
    assert json.loads(ruta.read_text(encoding="utf-8")) == contenido
