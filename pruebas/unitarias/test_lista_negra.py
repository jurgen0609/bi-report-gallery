"""Pruebas del escaneo de la lista negra y de sus excepciones.

Entradas  : ``herramientas.lista_negra`` y archivos en una carpeta temporal.
Salidas   : una prueba por regla, con términos inventados.
"""

from pathlib import Path

from herramientas.lista_negra import buscar_lista_negra, compilar_excepciones


def escribir(raiz: Path, texto: str) -> list[str]:
    (raiz / "nota.md").write_text(texto, encoding="utf-8")
    return ["nota.md"]


def test_da_archivo_y_linea_sin_el_termino(tmp_path: Path):
    archivos = escribir(tmp_path, "uno\nNombre De Cliente aquí\n")
    assert buscar_lista_negra(["nombre de cliente", ""], tmp_path, archivos) == ["nota.md:2"]


def test_la_excepcion_admite_solo_las_formas_declaradas(tmp_path: Path):
    # El término inventado «zafir» se admite en sus formas «zafiro» y «zafiros».
    excepciones = compilar_excepciones(["# comentario", "", r"zafiros?(?![a-z])"])
    archivos = escribir(tmp_path, "Zafiro\nmonto_zafiros\nzafir\nzafiring\nzafiro y zafir\n")
    assert buscar_lista_negra(["zafir"], tmp_path, archivos, excepciones) == [
        "nota.md:3",
        "nota.md:4",
        "nota.md:5",
    ]


def test_la_excepcion_no_oculta_otro_termino(tmp_path: Path):
    archivos = escribir(tmp_path, "zafiro de otracosa\n")
    excepciones = compilar_excepciones(["zafiro"])
    coincidencias = buscar_lista_negra(["zafir", "otracosa"], tmp_path, archivos, excepciones)
    assert coincidencias == ["nota.md:1"]
