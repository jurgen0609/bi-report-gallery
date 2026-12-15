"""Pruebas de los bookmarks que cambian el estado de una página completa (ADR 0025).

Entradas  : ``*.bookmark.json`` y ``visual.json`` del PBIP de cada reporte.
Salidas   : una prueba por reporte (todo marcador de página completa declara ocultos los visuales
            que su página arranca ocultos) y las pruebas de que un visual ausente se reporta.

El servicio muestra el visual que un bookmark de página completa no lista, aunque su
``visual.json`` diga ``isHidden``. Un bookmark con ``applyOnlyToTargetVisuals`` o con
``suppressDisplay`` no toca la visibilidad de los demás, así que no se revisa.
"""

import copy
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_REPORTES = RAIZ / "reportes"
MARCADOR_RESTABLECER = "RestablecerP1"
REPORTE_RESTABLECER = "desercion-educacion"


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def carpeta_definicion(reporte: str) -> Path:
    return next((CARPETA_REPORTES / reporte / "pbip").glob("*.Report")) / "definition"


def leer_marcadores(reporte: str) -> dict[str, dict]:
    """Los bookmarks de un reporte por nombre; vacío si no tiene la carpeta."""
    carpeta = carpeta_definicion(reporte) / "bookmarks"
    return {
        ruta.name.removesuffix(".bookmark.json"): leer_json(ruta)
        for ruta in sorted(carpeta.glob("*.bookmark.json"))
    }


def visuales_ocultos(reporte: str, pagina: str) -> set[str]:
    """Los visuales que una página declara ocultos por defecto (``isHidden`` en su visual.json)."""
    carpeta = carpeta_definicion(reporte) / "pages" / pagina / "visuals"
    contenidos = (leer_json(ruta) for ruta in carpeta.glob("*/visual.json"))
    return {contenido["name"] for contenido in contenidos if contenido.get("isHidden")}


def es_pagina_completa(marcador: dict) -> bool:
    """Dice si el bookmark toca todos los visuales de su página y no solo unos elegidos."""
    opciones = marcador.get("options", {})
    return not opciones.get("applyOnlyToTargetVisuals") and not opciones.get("suppressDisplay")


def revisar_marcador(reporte: str, marcador: dict) -> list[str]:
    """Revisa que un bookmark de página completa declare ocultos los visuales que arrancan ocultos.

    Args:
        reporte: nombre de la carpeta del reporte en ``reportes/``.
        marcador: contenido del ``*.bookmark.json``.

    Returns:
        Un problema por visual oculto que el bookmark no declara en ``display.mode: hidden``;
        vacío si el bookmark no es de página completa o cumple.
    """
    if not es_pagina_completa(marcador):
        return []
    problemas = []
    for pagina, seccion in marcador["explorationState"].get("sections", {}).items():
        declarados = seccion.get("visualContainers", {})
        for visual in sorted(visuales_ocultos(reporte, pagina)):
            modo = (
                declarados.get(visual, {}).get("singleVisual", {}).get("display", {}).get("mode")
            )
            if modo != "hidden":
                problemas.append(f"{marcador['name']}: no declara oculto a {visual} de {pagina}")
    return problemas


REPORTES = sorted(ruta.name for ruta in CARPETA_REPORTES.iterdir() if (ruta / "pbip").is_dir())
MARCADORES_REVISADOS = {
    (reporte, nombre)
    for reporte in REPORTES
    for nombre, marcador in leer_marcadores(reporte).items()
    if es_pagina_completa(marcador)
}


def test_el_restablecer_de_desercion_esta_entre_los_revisados():
    assert (REPORTE_RESTABLECER, MARCADOR_RESTABLECER) in MARCADORES_REVISADOS


@pytest.mark.parametrize("reporte", REPORTES)
def test_cada_marcador_de_pagina_completa_oculta_lo_que_arranca_oculto(reporte: str):
    problemas = [
        problema
        for marcador in leer_marcadores(reporte).values()
        for problema in revisar_marcador(reporte, marcador)
    ]
    assert problemas == []


@pytest.fixture
def restablecer() -> dict:
    return copy.deepcopy(leer_marcadores(REPORTE_RESTABLECER)[MARCADOR_RESTABLECER])


def test_un_visual_quitado_del_marcador_se_reporta(restablecer: dict):
    contenedores = restablecer["explorationState"]["sections"]["p1lista"]["visualContainers"]
    del contenedores["p1_pnl_origen"]
    assert revisar_marcador(REPORTE_RESTABLECER, restablecer) == [
        "RestablecerP1: no declara oculto a p1_pnl_origen de p1lista"
    ]


def test_un_marcador_sin_visuales_declarados_reporta_los_diez(restablecer: dict):
    restablecer["explorationState"]["sections"]["p1lista"]["visualContainers"] = {}
    assert len(revisar_marcador(REPORTE_RESTABLECER, restablecer)) == 10


def test_un_marcador_de_visuales_elegidos_no_se_revisa(restablecer: dict):
    restablecer["explorationState"]["sections"]["p1lista"]["visualContainers"] = {}
    restablecer["options"] = {"applyOnlyToTargetVisuals": True, "targetVisualNames": []}
    assert revisar_marcador(REPORTE_RESTABLECER, restablecer) == []
