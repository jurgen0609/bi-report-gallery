"""Pruebas del design system: contraste de los tokens, tema de Power BI y capa de diseño.

Entradas  : ``herramientas.medir_contraste``, ``herramientas.generar_tema_pbi`` y
            ``pruebas/datos/tokens_prueba.json``.
Salidas   : una prueba por cálculo y por regla.
"""

import json
import shutil
from pathlib import Path

import pytest

from herramientas.gate_qa import revisar_diseno, revisar_nivel
from herramientas.generar_tema_pbi import armar_temas, convertir_a_puntos, resolver_color_borde
from herramientas.medir_contraste import (
    armar_reporte,
    buscar_colores_sin_token,
    calcular_razon_contraste,
    componer_sobre,
    evaluar_pares,
    leer_colores,
    leer_pares,
    medir_reporte,
    resolver_fondo,
)

TOKENS_PRUEBA = Path(__file__).resolve().parents[1] / "datos" / "tokens_prueba.json"
CARPETA_NIVELES = Path(__file__).resolve().parents[2] / "diseno"


@pytest.fixture
def reporte(tmp_path: Path) -> Path:
    (tmp_path / "diseno").mkdir()
    shutil.copy(TOKENS_PRUEBA, tmp_path / "diseno" / "tokens.json")
    return tmp_path


def editar_tokens(reporte: Path, rol: str, valor: str) -> Path:
    ruta = reporte / "diseno" / "tokens.json"
    tokens = json.loads(ruta.read_text(encoding="utf-8"))
    tokens["color"]["claro"][rol]["$value"] = valor
    ruta.write_text(json.dumps(tokens), encoding="utf-8")
    return ruta


def test_blanco_sobre_negro_da_la_razon_maxima():
    assert calcular_razon_contraste("#FFFFFF", "#000000") == pytest.approx(21.0)


def test_la_razon_no_depende_del_orden():
    assert calcular_razon_contraste("#2952B8", "#FFFFFF") == pytest.approx(
        calcular_razon_contraste("#FFFFFF", "#2952B8")
    )


def test_un_color_contra_si_mismo_da_uno():
    assert calcular_razon_contraste("#59616E", "#59616E") == pytest.approx(1.0)


def test_gris_de_referencia_coincide_con_wcag():
    # Valor de referencia publicado por las herramientas de WebAIM: #767676 sobre blanco da 4,54.
    assert calcular_razon_contraste("#767676", "#FFFFFF") == pytest.approx(4.54, abs=0.01)


@pytest.mark.parametrize(
    ("tenue", "base", "esperado"),
    [
        ("#00000080", "#FFFFFF", "#7F7F7F"),
        ("#2952B800", "#F3F4F6", "#F3F4F6"),
        ("#2952B8FF", "#FFFFFF", "#2952B8"),
    ],
)
def test_un_tenue_se_compone_sobre_su_base(tenue, base, esperado):
    assert componer_sobre(tenue, base) == esperado


def test_un_fondo_tenue_se_mide_compuesto_y_sin_base_se_rechaza():
    colores = {"lienzo": "#F3F4F6", "principalTenue": "#2952B81A"}
    nombre, color = resolver_fondo(colores, ("principalTenue", "lienzo"))
    assert (nombre, color) == (
        "principalTenue sobre lienzo",
        componer_sobre("#2952B81A", "#F3F4F6"),
    )
    with pytest.raises(ValueError, match="no declara su base"):
        resolver_fondo(colores, "principalTenue")


def test_un_color_fuera_de_los_tokens_se_detecta(tmp_path):
    colores = {"claro": {"tinta": "#1F2430"}, "oscuro": {"tinta": "#E8ECF1"}}
    medidas = tmp_path / "Modelo.SemanticModel" / "definition" / "Medidas.tmdl"
    medidas.parent.mkdir(parents=True)
    medidas.write_text(
        'measure X = "#1f2430" & "#123456" & "#FFFFFF00" & "rgba(0, 0, 0, 0.16)"', encoding="utf-8"
    )
    cache = tmp_path / "Modelo.SemanticModel" / ".pbi" / "cache.json"
    cache.parent.mkdir()
    cache.write_text('{"color": "#ABCDEF"}', encoding="utf-8")
    cobertura = buscar_colores_sin_token(tmp_path, colores)
    assert cobertura.sin_token == {"#123456": ["Modelo.SemanticModel/definition/Medidas.tmdl"]}
    assert cobertura.sin_rol == ["#FFFFFF00", "rgba(0,0,0,0.16)"]
    assert cobertura.literales == 4
    assert "#123456" in armar_reporte([], cobertura)


def test_una_entidad_html_numerica_no_cuenta_como_color(tmp_path):
    colores = {"claro": {"tinta": "#1F2430"}}
    medidas = tmp_path / "Modelo.SemanticModel" / "definition" / "Medidas.tmdl"
    medidas.parent.mkdir(parents=True)
    medidas.write_text('measure X = "&#9662; &#x25BE; " & "#1F2430"', encoding="utf-8")
    cobertura = buscar_colores_sin_token(tmp_path, colores)
    assert cobertura.sin_token == {}
    assert cobertura.literales == 1


@pytest.mark.parametrize(("pixeles", "puntos"), [(12, 9.0), (13, 10.0), (14, 10.5), (40, 30.0)])
def test_convierte_pixeles_a_puntos_al_medio_punto(pixeles, puntos):
    assert convertir_a_puntos(pixeles) == puntos


@pytest.mark.parametrize(
    ("borde", "esperado"),
    [("#D5D9E0", "#D5D9E0"), ("#D5D9E0ff", "#D5D9E0"), ("#2E364200", "#1A2028")],
)
def test_el_borde_sale_como_rrggbb_y_transparente_toma_el_panel(borde, esperado):
    assert resolver_color_borde({"bordePanel": borde, "panel": "#1A2028"}) == esperado


def test_un_borde_semitransparente_se_rechaza():
    with pytest.raises(ValueError, match="borde inválido"):
        resolver_color_borde({"bordePanel": "#D5D9E080", "panel": "#FFFFFF"})


def test_los_tokens_de_prueba_cumplen():
    resultados = evaluar_pares(leer_colores(TOKENS_PRUEBA), leer_pares(TOKENS_PRUEBA))
    assert len(resultados) == 2
    assert all(resultado.cumple for resultado in resultados)


def test_un_par_bajo_su_minimo_es_un_problema(reporte: Path):
    editar_tokens(reporte, "tinta", "#B0B0B0")
    texto, problemas = medir_reporte(reporte)
    assert "no cumple" in texto
    assert problemas[0].startswith("claro: tinta sobre panel")


@pytest.mark.parametrize("valor", ["18181B", "#GGHHII", "#2952B81"])
def test_un_color_mal_escrito_se_rechaza(reporte: Path, valor):
    ruta = editar_tokens(reporte, "tinta", valor)
    with pytest.raises(ValueError, match=r"color\.claro\.tinta"):
        leer_colores(ruta)


def test_la_cifra_grande_se_topa_en_el_maximo_del_tema(tmp_path: Path):
    tokens = json.loads(TOKENS_PRUEBA.read_text(encoding="utf-8"))
    tokens["tipo"]["tamano"]["kpi"]["$value"]["value"] = 112
    ruta = tmp_path / "tokens.json"
    ruta.write_text(json.dumps(tokens), encoding="utf-8")
    temas = [json.loads(texto) for texto in armar_temas(ruta).values()]
    assert [tema["textClasses"]["callout"]["fontSize"] for tema in temas] == [60] * len(temas)


def test_el_tema_sale_de_los_tokens():
    temas = armar_temas(TOKENS_PRUEBA)
    tema = json.loads(temas["tema-claro.json"])
    assert list(temas) == ["tema-claro.json"]
    assert tema["name"] == "Tema de prueba (claro)"
    assert tema["dataColors"] == ["#1D4ED8", "#64748B"]
    assert tema["visualStyles"]["page"]["*"]["background"][0]["transparency"] == 100
    assert tema["visualStyles"]["*"]["*"]["border"][0]["color"]["solid"]["color"] == "#FFFFFF"


def tema_con_superficie(tmp_path: Path, superficie: str, elevacion: dict | None) -> dict:
    tokens = json.loads(TOKENS_PRUEBA.read_text(encoding="utf-8"))
    tokens["$extensions"]["galeria"]["superficie"] = superficie
    if elevacion:
        tokens["elevacion"] = elevacion
    ruta = tmp_path / "tokens.json"
    ruta.write_text(json.dumps(tokens), encoding="utf-8")
    return json.loads(armar_temas(ruta)["tema-claro.json"])


def test_la_superficie_flotante_lleva_sombra_y_borde_invisible(tmp_path: Path):
    def px(valor: int) -> dict:
        return {"$value": {"value": valor, "unit": "px"}}

    elevacion = {
        "color": {"$value": "#00000012"},
        "desplazamientoX": px(0),
        "desplazamientoY": px(6),
        "desenfoque": px(20),
        "extension": px(0),
    }
    estilos = tema_con_superficie(tmp_path, "flotante", elevacion)["visualStyles"]
    sombra = estilos["*"]["*"]["dropShadow"][0]
    assert (sombra["transparency"], sombra["angle"], sombra["shadowDistance"]) == (93, 90, 6)
    assert (sombra["shadowBlur"], sombra["color"]["solid"]["color"]) == (20, "#000000")
    assert estilos["*"]["*"]["border"][0]["color"]["solid"]["color"] == "#FFFFFF"
    assert estilos["slicer"]["*"]["dropShadow"] == [{"show": False}]


def test_la_superficie_por_luz_no_lleva_sombra(tmp_path: Path):
    estilos = tema_con_superficie(tmp_path, "luz", None)["visualStyles"]
    assert estilos["*"]["*"]["dropShadow"] == [{"show": False}]
    assert "slicer" not in estilos


def test_la_capa_de_diseno_exige_evidencia_y_temas_al_dia(reporte: Path):
    assert len(revisar_diseno(reporte)) == 2
    (reporte / "qa").mkdir()
    (reporte / "qa" / "contraste.md").write_text(medir_reporte(reporte)[0], encoding="utf-8")
    for nombre, texto in armar_temas(reporte / "diseno" / "tokens.json").items():
        (reporte / "diseno" / nombre).write_text(texto, encoding="utf-8")
    assert revisar_diseno(reporte) == []


@pytest.mark.parametrize("nivel", ["estrategico", "tactico", "operativo"])
def test_tokens_de_cada_nivel_cumplen_contraste_y_dan_tema(nivel: str):
    assert revisar_nivel(CARPETA_NIVELES / nivel) == []


def test_nivel_con_un_par_bajo_el_minimo_se_reporta(tmp_path: Path):
    original = CARPETA_NIVELES / "operativo" / "tokens.json"
    tokens = json.loads(original.read_text(encoding="utf-8"))
    colores = tokens["color"]["oscuro"]
    colores["tintaSuave"]["$value"] = colores["panel"]["$value"]
    (tmp_path / "tokens.json").write_text(json.dumps(tokens), encoding="utf-8")
    assert any("tintaSuave sobre panel" in problema for problema in revisar_nivel(tmp_path))
