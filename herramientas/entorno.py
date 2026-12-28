"""Carga el ``.env`` local sin pisar las variables que ya existen.

Entradas  : ``.env`` en la raíz del repo, si existe.
Salidas   : variables de entorno del proceso.
"""

import os
from pathlib import Path


def cargar_entorno(ruta: Path) -> None:
    """Lee líneas ``CLAVE=valor`` y las suma al entorno.

    Args:
        ruta: el archivo ``.env``; si no existe, no hace nada.
    """
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8-sig").splitlines():
        clave, separador, valor = linea.partition("=")
        if separador and not clave.lstrip().startswith("#"):
            os.environ.setdefault(clave.strip(), valor.strip())
