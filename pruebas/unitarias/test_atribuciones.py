"""Pruebas de la atribución que la ayuda de cada reporte debe a sus fuentes.

Entradas  : las medidas de ayuda del PBIP y ``diseno/fotos/fotos.json`` de ``comercial-banca`` y
            ``desercion-educacion``.
Salidas   : una prueba por autor de foto cuya licencia pide nombrarlo y, en
            ``desercion-educacion``, por la cita de los datos en sus 2 ayudas.
"""

import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


# La licencia CC BY pide nombrar al autor en su ayuda.
COMERCIAL = RAIZ / "reportes" / "comercial-banca"
MEDIDAS_COMERCIAL = (
    COMERCIAL / "pbip" / "comercial-banca.SemanticModel" / "definition" / "tables" / "Medidas.tmdl"
)


def test_comercial_la_ayuda_nombra_a_cada_autor_que_lo_pide():
    texto = MEDIDAS_COMERCIAL.read_text(encoding="utf-8")
    inicio = texto.index("measure 'HTML Ayuda Metas'")
    ayuda = texto[inicio : texto.index("\n\tmeasure ", inicio + 1)]
    fotos = leer_json(COMERCIAL / "diseno" / "fotos" / "fotos.json")["fotos"]
    autores = [f["credito"].split(", de ")[-1] for f in fotos if f["licencia"] == "by 2.0"]

    assert autores
    for autor in autores:
        assert autor in ayuda, autor
    assert "(CC BY 2.0)" in ayuda


# En deserción, los autores de las fotos y la cita de UCI cierran su «¿Cómo leer?» (D61).
DESERCION = RAIZ / "reportes" / "desercion-educacion"
MEDIDAS_DESERCION = (
    DESERCION
    / "pbip"
    / "desercion-educacion.SemanticModel"
    / "definition"
    / "tables"
    / "Medidas.tmdl"
)
CITA_DATOS = "doi.org/10.24432/C5MC89 (CC BY 4.0)"


def leer_medida(ruta: Path, nombre: str) -> str:
    texto = ruta.read_text(encoding="utf-8")
    inicio = texto.index(f"measure '{nombre}'")
    return texto[inicio : texto.index("\n\tmeasure ", inicio + 1)]


@pytest.mark.parametrize("medida", ["HTML Ayuda Lista", "HTML Ayuda Modelo"])
def test_desercion_cada_ayuda_cita_el_origen_de_los_datos(medida):
    assert CITA_DATOS in leer_medida(MEDIDAS_DESERCION, medida)


def test_desercion_la_ayuda_de_las_fotos_nombra_a_cada_autor_que_lo_pide():
    ayuda = leer_medida(MEDIDAS_DESERCION, "HTML Ayuda Lista")
    fotos = leer_json(DESERCION / "diseno" / "fotos" / "fotos.json")["fotos"]
    autores = [
        f["credito"].split(", de ")[-1]
        for f in fotos
        if f["licencia"] in {"by 2.0", "by-sa 2.0"} and f["id"] != "todas"
    ]

    assert autores
    for autor in autores:
        assert autor in ayuda, autor
