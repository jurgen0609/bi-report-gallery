"""Pruebas de los derivados de un reporte rediseñado: chrome, Vega, color, contenedor y catálogo.

Entradas  : ``herramientas.generar_derivados``, las capas de ``diseno/`` y los reportes cero.
Salidas   : una prueba por regla de generación.
"""

import json
import shutil
from pathlib import Path

import pytest

from herramientas.componer_tokens import componer_estilo
from herramientas.gate_qa import revisar_diseno
from herramientas.generar_derivados import (
    COLORES_RIEL,
    PATRON_VISUALES,
    aplicar_contenedor,
    armar_config_vega,
    armar_contenedor,
    armar_medidas_color,
    armar_tema_chrome,
    armar_variables_marcas,
    derivados_reporte,
    es_superficie,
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
ESTILO_PLANO = {
    "nivel": "operativo",
    "marca": "brezania",
    "direccion": {
        "modo": "oscuro",
        "superficie": "plana",
        "radio": "recto",
        "riel": "compacto",
    },
}
APAGADO = {"expr": {"Literal": {"Value": "false"}}}
REDISENADOS = [
    ruta.parents[1]
    for ruta in sorted(RAIZ.glob("reportes/*/diseno/tokens.json"))
    if derivados_reporte(ruta.parents[1])
]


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


def test_el_riel_compacto_reemplaza_al_ancho_y_deja_la_marca_para_los_datos():
    tokens = componer_estilo(RAIZ, ESTILO_PLANO)
    tema = armar_tema_chrome(tokens, "operativo", "reportes/x/diseno/tokens.json")
    assert "rielAncho" not in tema["geometria"]
    assert tema["geometria"]["rielCompacto"]["filtros"]["y"] > tema["geometria"]["titular"]["y"]
    assert tema["colores"]["rielPaginaActiva"] == "{color.oscuro.tinta}"
    assert PATRON_COLOR_LITERAL.findall(str(tema["colores"])) == []


def test_el_riel_con_iconos_suma_la_cabecera_con_el_nombre_de_la_pagina():
    direccion = ESTILO_PLANO["direccion"] | {"riel": "iconos"}
    tokens = componer_estilo(RAIZ, ESTILO_PLANO | {"direccion": direccion})
    tema = armar_tema_chrome(tokens, "operativo", "reportes/x/diseno/tokens.json")
    riel = tema["geometria"]["rielCompacto"]
    cabecera = riel["cabecera"]
    assert cabecera["titulo"]["y"] < cabecera["subtitulo"]["y"] < riel["filtros"]["y"]
    assert riel["pagina"]["icono"]["paso"] > riel["pagina"]["icono"]["bloque"]["h"]
    assert tema["colores"]["rielPaginaActiva"] == "{color.oscuro.accion}"
    assert PATRON_COLOR_LITERAL.findall(str(tema["colores"])) == []


def test_el_riel_ancho_con_iconos_suma_la_cabecera_y_conserva_los_filtros_en_el_riel():
    direccion = ESTILO_PLANO["direccion"] | {"riel": "ancho-iconos"}
    tokens = componer_estilo(RAIZ, ESTILO_PLANO | {"direccion": direccion})
    tema = armar_tema_chrome(tokens, "operativo", "reportes/x/diseno/tokens.json")
    geometria = tema["geometria"]
    cabecera = geometria["rielAncho"]["cabecera"]
    assert "rielCompacto" not in geometria
    assert cabecera["titulo"]["y"] < cabecera["subtitulo"]["y"] <= geometria["cabecera"]["h"]
    normal = componer_estilo(RAIZ, ESTILO_PLANO | {"direccion": direccion | {"riel": "ancho"}})
    tema_normal = armar_tema_chrome(normal, "operativo", "reportes/x/diseno/tokens.json")
    assert "cabecera" not in tema_normal["geometria"]["rielAncho"]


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


def test_un_reporte_con_superficie_vigente_no_tiene_derivados_nuevos(tmp_path: Path):
    (tmp_path / "diseno").mkdir()
    vigente = {"$extensions": {"galeria": {"nombreTema": "Vigente"}}}
    (tmp_path / "diseno" / "tokens.json").write_text(json.dumps(vigente), encoding="utf-8")

    assert derivados_reporte(tmp_path) == {}


def leer_literales(contenedor: dict, nombre: str) -> dict[str, str]:
    """Deja cada propiedad del contenedor con su literal."""
    literales = {}
    for clave, valor in contenedor[nombre][0]["properties"].items():
        expresion = valor["solid"]["color"] if "solid" in valor else valor
        literales[clave] = expresion["expr"]["Literal"]["Value"]
    return literales


def armar_visual(contenedor: dict) -> str:
    """Arma un ``visual.json`` mínimo con el contenedor dado."""
    visual = {"name": "kpi", "visual": {"visualType": "x", "visualContainerObjects": contenedor}}
    return json.dumps(visual, ensure_ascii=False, indent=2)


def test_el_contenedor_flotante_lleva_los_literales_probados_en_el_servicio(tokens: dict):
    contenedor = armar_contenedor(tokens)
    assert leer_literales(contenedor, "background") == {
        "show": "true",
        "color": "'#FFFFFF'",
        "transparency": "0D",
    }
    assert leer_literales(contenedor, "border")["show"] == "true"
    assert leer_literales(contenedor, "dropShadow") == {
        "show": "true",
        "position": "'Outer'",
        "preset": "'Custom'",
        "color": "'#000000'",
        "transparency": "93D",
        "angle": "90D",
        "shadowDistance": "6D",
        "shadowBlur": "20D",
        "shadowSpread": "0D",
    }


def test_el_contenedor_por_luz_apaga_la_sombra_y_conserva_el_radio():
    direccion = {"modo": "oscuro", "superficie": "luz", "radio": "suave"}
    estilo = {"nivel": "operativo", "marca": "brezania", "direccion": direccion}
    contenedor = armar_contenedor(componer_estilo(RAIZ, estilo))
    assert leer_literales(contenedor, "dropShadow") == {"show": "false"}
    assert leer_literales(contenedor, "border")["radius"] == "12D"


def test_la_superficie_plana_apaga_la_caja_del_visual():
    contenedor = armar_contenedor(componer_estilo(RAIZ, ESTILO_PLANO))
    assert leer_literales(contenedor, "background")["show"] == "false"
    assert leer_literales(contenedor, "border")["show"] == "false"
    assert leer_literales(contenedor, "dropShadow") == {"show": "false"}
    primera = aplicar_contenedor(armar_visual({}), contenedor)
    assert aplicar_contenedor(primera, contenedor) == primera


def test_un_visual_sin_superficie_no_se_toca(tokens: dict):
    texto = armar_visual({"background": [{"properties": {"show": APAGADO}}]})
    assert aplicar_contenedor(texto, armar_contenedor(tokens)) == texto
    grupo = '{"name": "grp", "visualGroup": {}}'
    assert aplicar_contenedor(grupo, armar_contenedor(tokens)) == grupo


def test_aplicar_el_contenedor_conserva_lo_demas_y_el_formato_de_desktop(tokens: dict):
    contenedor = armar_contenedor(tokens)
    titulo = [{"properties": {"show": APAGADO}}]
    primera = aplicar_contenedor(armar_visual({"title": titulo}), contenedor)
    objetos = json.loads(primera)["visual"]["visualContainerObjects"]
    assert objetos == {"title": titulo, **contenedor}
    compacto = json.dumps(json.loads(primera))
    assert aplicar_contenedor(compacto, contenedor) == compacto


def listar_superficies(carpeta: Path) -> list[Path]:
    return [
        ruta
        for ruta in sorted(carpeta.glob(PATRON_VISUALES))
        if es_superficie(json.loads(ruta.read_text(encoding="utf-8")))
    ]


# Un reporte rediseñado que no tiene visuales no tiene contenedor que revisar: entra al tenerlos.
CON_SUPERFICIES = [carpeta for carpeta in REDISENADOS if listar_superficies(carpeta)]


@pytest.mark.parametrize("carpeta", CON_SUPERFICIES, ids=lambda carpeta: carpeta.name)
def test_el_gate_detecta_un_visual_sin_su_contenedor(carpeta: Path, tmp_path: Path):
    copia = tmp_path / carpeta.name
    shutil.copytree(carpeta, copia, ignore=shutil.ignore_patterns("*.abf"))
    superficies = listar_superficies(copia)
    visual = json.loads(superficies[0].read_text(encoding="utf-8"))
    del visual["visual"]["visualContainerObjects"]["background"]
    superficies[0].write_text(json.dumps(visual), encoding="utf-8")
    relativa = superficies[0].relative_to(copia).as_posix()
    assert f"{carpeta.name}: {relativa} desactualizado" in revisar_diseno(copia)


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
