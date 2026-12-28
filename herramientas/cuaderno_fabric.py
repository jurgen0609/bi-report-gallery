"""Lee como Python los cuadernos de Fabric que llaman a otro con ``%run``.

Entradas  : ``notebook-content.py`` de los cuadernos versionados.
Salidas   : su texto con cada ``%run`` comentado y, para los linters, una copia en otra carpeta.
Ejecución : la usan el gate y las pruebas de Spark.
"""

import re
import shutil
from collections.abc import Sequence
from pathlib import Path

NOMBRE_CUADERNO = "notebook-content.py"
# Fabric solo reconoce %run como línea suelta: con «# MAGIC» delante, al traer de Git duplica la
# celda. Python no la entiende, así que se comenta antes de leer el archivo.
PATRON_RUN = re.compile(r"^%run ", re.MULTILINE)


def leer_como_python(ruta: Path) -> str:
    """Devuelve el cuaderno con sus ``%run`` comentados."""
    return PATRON_RUN.sub("# MAGIC %run ", ruta.read_text(encoding="utf-8"))


def llama_a_otro(ruta: Path) -> bool:
    """Indica si el archivo es un cuaderno con ``%run``."""
    return ruta.name == NOMBRE_CUADERNO and bool(
        PATRON_RUN.search(ruta.read_text(encoding="utf-8"))
    )


def copiar_como_python(raiz: Path, rutas: Sequence[str], destino: Path) -> list[str]:
    """Cambia, en una lista de archivos, cada cuaderno con ``%run`` por una copia legible.

    La copia conserva su ruta relativa y va con ``ruff.toml``, para que valgan las mismas reglas.

    Args:
        raiz: raíz del repo.
        rutas: archivos, relativos a la raíz.
        destino: carpeta temporal para las copias.

    Returns:
        Las mismas rutas, con las de esos cuadernos apuntando a su copia.
    """
    shutil.copy(raiz / "ruff.toml", destino / "ruff.toml")
    resultado = []
    for ruta in rutas:
        if not llama_a_otro(raiz / ruta):
            resultado.append(ruta)
            continue
        copia = destino / ruta
        copia.parent.mkdir(parents=True, exist_ok=True)
        copia.write_text(leer_como_python(raiz / ruta), encoding="utf-8", newline="\n")
        resultado.append(str(copia))
    return resultado
