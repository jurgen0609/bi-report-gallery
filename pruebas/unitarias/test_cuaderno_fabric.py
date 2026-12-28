"""Pruebas de la lectura de los cuadernos de Fabric con ``%run``.

Entradas  : cuadernos de ejemplo y los versionados en ``reportes``.
Salidas   : una prueba por garantía.
"""

from pathlib import Path

from herramientas.cuaderno_fabric import copiar_como_python, leer_como_python, llama_a_otro

RAIZ = Path(__file__).resolve().parents[2]
CUADERNOS = sorted(RAIZ.glob("reportes/*/fabric/*.Notebook/notebook-content.py"))


def armar_cuaderno(raiz: Path, nombre: str, contenido: str) -> str:
    ruta = Path(f"{nombre}.Notebook") / "notebook-content.py"
    (raiz / ruta).parent.mkdir()
    (raiz / ruta).write_text(contenido, encoding="utf-8")
    return ruta.as_posix()


def test_un_run_suelto_queda_como_comentario(tmp_path: Path):
    ruta = tmp_path / armar_cuaderno(tmp_path, "nb", "x = 1\n%run nb_lib\n")
    assert leer_como_python(ruta) == "x = 1\n# MAGIC %run nb_lib\n"


def test_solo_se_copian_los_cuadernos_con_run(tmp_path: Path):
    raiz, destino = tmp_path / "raiz", tmp_path / "destino"
    raiz.mkdir()
    destino.mkdir()
    (raiz / "ruff.toml").write_text("line-length = 99\n", encoding="utf-8")
    con_run = armar_cuaderno(raiz, "nb_con", "%run nb_lib\n")
    sin_run = armar_cuaderno(raiz, "nb_sin", "x = 1\n")
    rutas = copiar_como_python(raiz, [con_run, sin_run], destino)
    assert rutas == [str(destino / con_run), sin_run]
    assert (destino / con_run).read_text(encoding="utf-8") == "# MAGIC %run nb_lib\n"


def test_ningun_cuaderno_comenta_el_run():
    # Con «# MAGIC» delante, Fabric duplica la celda al traerla de Git.
    assert any(llama_a_otro(ruta) for ruta in CUADERNOS)
    comentados = [r.parent.name for r in CUADERNOS if "# MAGIC %run" in r.read_text("utf-8")]
    assert comentados == []
