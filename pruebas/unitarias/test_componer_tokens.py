"""Pruebas del compositor de tokens: capas, marcas de empresa, contraste e idempotencia.

Entradas  : ``herramientas.componer_tokens`` y las capas versionadas en ``diseno/``.
Salidas   : una prueba por regla de composición.
"""

import json
import shutil
from pathlib import Path

import pytest

from herramientas import componer_tokens
from herramientas.componer_tokens import (
    componer,
    componer_todos,
    fusionar,
    revisar_derivados,
    serializar,
)
from herramientas.medir_contraste import evaluar_pares, extraer_colores, extraer_pares

RAIZ_REPO = Path(__file__).resolve().parents[2]
NIVELES = ("estrategico", "tactico", "operativo")
# Marca, nivel en el que se prueba, modo y superficie.
EMPRESAS = [
    ("plenabank", "tactico", "claro", "flotante"),
    ("brezania", "operativo", "oscuro", "luz"),
    ("cuprandes", "operativo", "oscuro", "luz"),
    ("p1", "tactico", "claro", "flotante"),
]


def escribir_estilo(carpeta: Path, nivel: str, marca: str, modo: str, superficie: str) -> Path:
    carpeta.mkdir(parents=True, exist_ok=True)
    estilo = {
        "nivel": nivel,
        "marca": marca,
        "direccion": {"modo": modo, "superficie": superficie},
    }
    (carpeta / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    return carpeta


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    shutil.copytree(
        RAIZ_REPO / "diseno", tmp_path / "diseno", ignore=shutil.ignore_patterns("*.png")
    )
    return tmp_path


@pytest.fixture
def reporte(repo: Path) -> Path:
    carpeta = repo / "reportes" / "prueba" / "diseno"
    return escribir_estilo(carpeta, "tactico", "transicion-tactico", "claro", "vigente")


def test_la_capa_nueva_manda_y_la_clave_conserva_su_lugar():
    anterior = {"a": {"x": 1, "y": 2}, "b": 3}
    fusion = fusionar(anterior, {"c": 4, "a": {"y": 5, "z": 6}})
    assert fusion == {"a": {"x": 1, "y": 5, "z": 6}, "b": 3, "c": 4}
    assert list(fusion) == ["a", "b", "c"]
    assert anterior == {"a": {"x": 1, "y": 2}, "b": 3}


@pytest.mark.parametrize("nivel", NIVELES)
def test_la_marca_de_transicion_no_suma_tokens_del_sistema_nuevo(repo: Path, nivel: str):
    tokens = componer(repo, repo / "diseno" / nivel)
    assert "elevacion" not in tokens
    assert set(tokens["tipo"]) == {"familia", "familiaSemibold", "tamano"}
    assert tokens["dimension"]["radio"]["$value"]["unit"] == "px"


@pytest.mark.parametrize(("marca", "nivel", "modo", "superficie"), EMPRESAS)
def test_cada_empresa_compone_con_sus_estados_y_cumple_aa(
    repo: Path, marca: str, nivel: str, modo: str, superficie: str
):
    carpeta = escribir_estilo(repo / "reportes" / marca / "diseno", nivel, marca, modo, superficie)
    tokens = componer(repo, carpeta)
    colores = extraer_colores(tokens)
    assert {"contexto", "accionSuave", "marcaTinta", "aviso", "falla"} <= set(colores[modo])
    resultados = evaluar_pares(colores, extraer_pares(tokens, marca))
    assert resultados
    assert [r for r in resultados if not r.cumple] == []
    assert tokens["tipo"]["pesoCifra"]["$value"] == 700
    assert ("elevacion" in tokens) == (superficie == "flotante")


@pytest.mark.parametrize(
    ("campo", "valor", "mensaje"),
    [("modo", "oscuro", "no tiene el modo"), ("superficie", "vidrio", "no está en la base")],
)
def test_una_direccion_que_no_existe_se_rechaza(
    repo: Path, reporte: Path, campo: str, valor: str, mensaje: str
):
    estilo = json.loads((reporte / "estilo.json").read_text(encoding="utf-8"))
    estilo["direccion"][campo] = valor
    (reporte / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    with pytest.raises(ValueError, match=mensaje):
        componer(repo, reporte)


def test_una_empresa_no_redeclara_los_colores_de_estado(repo: Path):
    ruta = repo / "diseno" / "marcas" / "plenabank" / "marca.json"
    marca = json.loads(ruta.read_text(encoding="utf-8"))
    marca["color"]["claro"]["falla"] = {"$value": "#000000"}
    ruta.write_text(json.dumps(marca), encoding="utf-8")
    carpeta = escribir_estilo(
        repo / "reportes" / "x" / "diseno", "tactico", "plenabank", "claro", "flotante"
    )
    with pytest.raises(ValueError, match="estados son de la base: falla"):
        componer(repo, carpeta)


def editar_plenabank(repo: Path, rol: str, valor: str) -> Path:
    ruta = repo / "diseno" / "marcas" / "plenabank" / "marca.json"
    marca = json.loads(ruta.read_text(encoding="utf-8"))
    marca["color"]["claro"][rol] = {"$value": valor}
    ruta.write_text(json.dumps(marca), encoding="utf-8")
    return escribir_estilo(
        repo / "reportes" / "x" / "diseno", "tactico", "plenabank", "claro", "flotante"
    )


def test_un_alias_de_color_sale_con_el_hex_del_rol(repo: Path):
    carpeta = editar_plenabank(repo, "foco", "{color.claro.accion}")
    colores = extraer_colores(componer(repo, carpeta))["claro"]
    assert colores["foco"] == colores["accion"]
    assert colores["principal"] == colores["accion"]
    assert colores["serieSecundaria"] == colores["contexto"]


@pytest.mark.parametrize(
    ("valor", "mensaje"),
    [
        ("{color.claro.inexistente}", "no existe"),
        ("{color.oscuro.accion}", "no existe"),
        ("{color.claro.principal}", "otro alias"),
    ],
)
def test_un_alias_de_color_invalido_se_rechaza(repo: Path, valor: str, mensaje: str):
    carpeta = editar_plenabank(repo, "foco", valor)
    with pytest.raises(ValueError, match=mensaje):
        componer(repo, carpeta)


def test_la_direccion_puede_cambiar_el_radio_del_nivel(repo: Path):
    carpeta = escribir_estilo(
        repo / "reportes" / "x" / "diseno", "operativo", "brezania", "oscuro", "luz"
    )
    assert componer(repo, carpeta)["dimension"]["radio"]["$value"]["value"] == 0
    estilo = json.loads((carpeta / "estilo.json").read_text(encoding="utf-8"))
    estilo["direccion"]["radio"] = "suave"
    (carpeta / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    tokens = componer(repo, carpeta)
    assert tokens["dimension"]["radio"]["$value"]["value"] == 12
    assert tokens["$extensions"]["galeria"]["superficie"] == "luz"
    estilo["direccion"]["radio"] = "ovalado"
    (carpeta / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    with pytest.raises(ValueError, match="radio ovalado"):
        componer(repo, carpeta)


def test_la_direccion_puede_elegir_el_riel(repo: Path):
    carpeta = escribir_estilo(
        repo / "reportes" / "x" / "diseno", "operativo", "brezania", "oscuro", "plana"
    )
    assert "riel" not in componer(repo, carpeta)["$extensions"]["galeria"]
    estilo = json.loads((carpeta / "estilo.json").read_text(encoding="utf-8"))
    estilo["direccion"]["riel"] = "compacto"
    (carpeta / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    assert componer(repo, carpeta)["$extensions"]["galeria"]["riel"] == "compacto"
    estilo["direccion"]["riel"] = "doble"
    (carpeta / "estilo.json").write_text(json.dumps(estilo), encoding="utf-8")
    with pytest.raises(ValueError, match="riel doble"):
        componer(repo, carpeta)


def test_dos_corridas_escriben_los_mismos_bytes(repo: Path, reporte: Path, monkeypatch):
    monkeypatch.setattr(componer_tokens, "RAIZ", repo)
    assert componer_tokens.main([]) == 0
    primera = (reporte / "tokens.json").read_bytes()
    assert componer_tokens.main([]) == 0
    assert (reporte / "tokens.json").read_bytes() == primera
    assert b"\r\n" not in primera
    assert revisar_derivados(repo) == []


def test_un_par_bajo_su_minimo_no_escribe_ningun_derivado(repo: Path, reporte: Path, monkeypatch):
    monkeypatch.setattr(componer_tokens, "RAIZ", repo)
    ruta = repo / "diseno" / "marcas" / "transicion-tactico" / "marca.json"
    marca = json.loads(ruta.read_text(encoding="utf-8"))
    marca["color"]["claro"]["tinta"]["$value"] = "#EEEEEE"
    ruta.write_text(json.dumps(marca), encoding="utf-8")
    antes = (repo / "diseno" / "tactico" / "tokens.json").read_bytes()
    assert componer_tokens.main([]) == 1
    assert not (reporte / "tokens.json").exists()
    assert (repo / "diseno" / "tactico" / "tokens.json").read_bytes() == antes
    assert any("tinta sobre panel" in problema for problema in componer_todos(repo)[1])


def test_un_derivado_editado_a_mano_se_reporta(repo: Path, reporte: Path):
    texto = serializar(componer(repo, reporte))
    (reporte / "tokens.json").write_text(texto.replace("#2952B8", "#000000"), encoding="utf-8")
    assert any("reportes/prueba/diseno/tokens.json" in p for p in revisar_derivados(repo))


def test_un_reporte_con_tokens_y_sin_estilo_se_reporta(repo: Path, reporte: Path):
    (reporte / "tokens.json").write_text("{}", encoding="utf-8")
    (reporte / "estilo.json").unlink()
    assert revisar_derivados(repo) == ["reportes/prueba/diseno: falta estilo.json"]


def test_los_derivados_versionados_estan_al_dia():
    assert revisar_derivados(RAIZ_REPO) == []
