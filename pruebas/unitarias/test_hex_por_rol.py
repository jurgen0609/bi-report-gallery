"""Pruebas de la lista de colores por rol: agrupación, compartidos, usos y salida.

Entradas  : tokens y un PBIP mínimos que cada prueba crea en una carpeta temporal.
Salidas   : ninguna; falla si un color compartido por 2 roles de un mismo modo no se lista, si uno
            repetido entre modos se marca como compartido o si la salida no se escribe.
Ejecución : ``.venv/Scripts/python -m pytest pruebas/unitarias/test_hex_por_rol.py``.
"""

import json
from pathlib import Path

import pytest

from herramientas import hex_por_rol

COLORES = {
    "claro": {"principal": "#2952B8", "accion": "#2952b8", "tinta": "#1C2128"},
    "oscuro": {"principal": "#6F8FE8", "accion": "#2952B8", "tinta": "#F5F6F8"},
}


def escribir_reporte(carpeta: Path) -> None:
    """Crea los tokens y un PBIP mínimos de un reporte de prueba."""
    (carpeta / "diseno").mkdir(parents=True)
    tokens = {
        "color": {
            "$type": "color",
            **{
                modo: {rol: {"$value": valor} for rol, valor in roles.items()}
                for modo, roles in COLORES.items()
            },
        }
    }
    (carpeta / "diseno" / "tokens.json").write_text(json.dumps(tokens), encoding="utf-8")
    visuales = carpeta / "pbip" / "informe.Report" / "visual"
    visuales.mkdir(parents=True)
    (visuales / "a.json").write_text('{"c": "#2952B8", "d": "#2952b8", "e": "#1C2128"}', "utf-8")
    cache = carpeta / "pbip" / ".pbi"
    cache.mkdir()
    (cache / "cache.json").write_text('{"c": "#2952B8"}', encoding="utf-8")


@pytest.fixture
def reporte(tmp_path: Path) -> Path:
    """Carpeta de un reporte de prueba."""
    carpeta = tmp_path / "reporte"
    escribir_reporte(carpeta)
    return carpeta


def test_agrupa_los_roles_por_color_sin_distinguir_mayusculas():
    agrupados = hex_por_rol.agrupar_roles(COLORES)
    assert agrupados["#2952B8"]["claro"] == ["principal", "accion"]
    assert agrupados["#2952B8"]["oscuro"] == ["accion"]


def test_un_color_con_dos_roles_en_un_mismo_modo_es_compartido():
    compartidos = hex_por_rol.listar_compartidos(hex_por_rol.agrupar_roles(COLORES))
    assert compartidos == {"#2952B8": {"claro": ["principal", "accion"]}}


def test_un_color_repetido_entre_modos_con_un_rol_por_modo_no_es_compartido():
    colores = {"claro": {"tinta": "#112233"}, "oscuro": {"fondo": "#112233"}}
    assert hex_por_rol.listar_compartidos(hex_por_rol.agrupar_roles(colores)) == {}


def test_cuenta_los_usos_por_archivo_y_salta_la_cache(reporte: Path):
    usos = hex_por_rol.contar_usos(reporte / "pbip")
    assert usos["#2952B8"] == {"informe.Report/visual/a.json": 2}
    assert usos["#1C2128"] == {"informe.Report/visual/a.json": 1}


def test_la_lista_pone_los_compartidos_arriba_con_sus_usos(reporte: Path):
    texto, compartidos = hex_por_rol.listar_reporte(reporte)
    assert compartidos == 1
    seccion = texto.split("## Todos los colores")[0]
    assert "| #2952B8 | claro: principal, accion | 2 en 1 archivos:" in seccion
    assert "#1C2128" not in seccion


def test_un_color_sin_uso_literal_lo_dice(reporte: Path):
    texto, _ = hex_por_rol.listar_reporte(reporte)
    assert "| #6F8FE8 | oscuro: principal | sin uso literal en el PBIP |" in texto


def test_sin_compartidos_la_lista_lo_dice(tmp_path: Path):
    carpeta = tmp_path / "reporte"
    escribir_reporte(carpeta)
    tokens = json.loads((carpeta / "diseno" / "tokens.json").read_text(encoding="utf-8"))
    tokens["color"]["claro"]["accion"]["$value"] = "#112233"
    (carpeta / "diseno" / "tokens.json").write_text(json.dumps(tokens), encoding="utf-8")
    texto, compartidos = hex_por_rol.listar_reporte(carpeta)
    assert compartidos == 0
    assert "Ninguno: cada color de un modo es de un solo rol." in texto


def test_main_escribe_la_salida_y_devuelve_cero(reporte: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(hex_por_rol, "RAIZ", reporte.parent)
    carpeta_reportes = reporte.parent / "reportes"
    carpeta_reportes.mkdir()
    reporte.rename(carpeta_reportes / "reporte")
    assert hex_por_rol.main(["--reporte", "reporte"]) == 0
    salida = carpeta_reportes / "reporte" / "qa" / "hex_por_rol.md"
    assert salida.read_text(encoding="utf-8").startswith("# Colores por rol")
