"""Pruebas de los derivados de un reporte rediseñado: chrome, Vega, medidas de color y catálogo.

Entradas  : ``herramientas.generar_derivados``, las capas de ``diseno/`` y los reportes cero.
Salidas   : una prueba por regla de generación.
"""

from pathlib import Path

import pytest

from herramientas.componer_tokens import componer_estilo
from herramientas.generar_derivados import (
    COLORES_RIEL,
    armar_config_vega,
    armar_medidas_color,
    armar_tema_chrome,
    armar_variables_marcas,
    derivados_reporte,
    nombrar_medida_color,
    reemplazar_medidas_color,
)
from herramientas.medir_contraste import PATRON_COLOR_LITERAL

RAIZ = Path(__file__).resolve().parents[2]
ESTILO = {
    "nivel": "tactico",
    "marca": "plenabank",
    "direccion": {"modo": "claro", "superficie": "flotante"},
}
TABLA = (
    "table Medidas\n"
    "\t/// Propósito : color propio del reporte.\n"
    "\tmeasure 'CO Barra Real' = \"#000000\"\n"
    "\n"
    "\tcolumn Columna1\n"
)


@pytest.fixture(scope="module")
def tokens() -> dict:
    return componer_estilo(RAIZ, ESTILO)


@pytest.mark.parametrize(
    ("rol", "nombre"),
    [("tinta", "CO Tinta"), ("tintaSuave", "CO Tinta Suave"), ("accion", "CO Accion")],
)
def test_la_medida_de_color_se_nombra_por_su_rol(rol: str, nombre: str):
    assert nombrar_medida_color(rol) == nombre


def test_el_tema_del_chrome_no_escribe_colores_fuera_de_los_iconos(tokens: dict):
    tema = armar_tema_chrome(tokens, "tactico", "reportes/x/diseno/tokens.json")
    assert set(COLORES_RIEL) <= set(tema["colores"])
    assert PATRON_COLOR_LITERAL.findall(str(tema["colores"])) == []
    assert tema["plantilla"] == "ejecutivo-84"
    assert "corte" not in tema["geometria"]


def test_la_config_de_vega_toma_el_foco_de_los_tokens(tokens: dict):
    foco = tokens["color"]["claro"]["foco"]["$value"]
    assert armar_config_vega(tokens)["style"]["foco"]["stroke"] == foco


def test_reemplazar_las_medidas_de_color_es_idempotente_y_respeta_las_del_reporte(tokens: dict):
    bloque = armar_medidas_color(tokens, "x")
    primera = reemplazar_medidas_color(TABLA, bloque)
    assert reemplazar_medidas_color(primera, bloque) == primera
    assert "measure 'CO Barra Real'" in primera
    assert primera.count("measure 'CO Accion'") == 1
    assert primera.index("measure 'CO Accion'") < primera.index("\tcolumn Columna1")


def test_reemplazar_no_mueve_el_bloque_de_su_lugar(tokens: dict):
    bloque = armar_medidas_color(tokens, "x")
    con_bloque = reemplazar_medidas_color(TABLA, bloque)
    posterior = "\t/// Propósito : tarjeta.\n\tmeasure 'HTML Tarjeta' = 1\n\n\tcolumn Columna1\n"
    tabla = con_bloque.replace("\tcolumn Columna1\n", posterior)
    assert reemplazar_medidas_color(tabla, bloque) == tabla


def test_una_tabla_sin_la_columna_se_rechaza(tokens: dict):
    with pytest.raises(ValueError, match="falta la columna"):
        reemplazar_medidas_color("table Medidas\n", armar_medidas_color(tokens, "x"))


def test_un_reporte_con_superficie_vigente_no_tiene_derivados_nuevos():
    assert derivados_reporte(RAIZ / "reportes" / "comercial-banca") == {}


def test_el_catalogo_trae_una_regla_por_marca():
    texto = armar_variables_marcas(RAIZ)
    for marca in ("plenabank", "brezania", "cuprandes", "p1"):
        assert f'[data-marca="{marca}"]' in texto


@pytest.mark.parametrize(
    "ruta", sorted(RAIZ.glob("diseno/componentes/patrones/*.dax")), ids=lambda ruta: ruta.stem
)
def test_los_comentarios_de_un_patron_no_llevan_marcadores(ruta: Path):
    # Un reemplazo de varias líneas dentro de un comentario parte la medida y el TMDL no carga.
    lineas = ruta.read_text(encoding="utf-8").split("\n")

    assert not [linea for linea in lineas if linea.lstrip().startswith("//") and "{{" in linea]
