"""Lee los parámetros del sector salud.

Entradas  : ``generadores/salud/parametros.toml``.
Salidas   : el documento como diccionario.
"""

import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

RUTA_PARAMETROS = Path(__file__).resolve().parent / "parametros.toml"

type Parametros = Mapping[str, Any]


def cargar_parametros(ruta: Path = RUTA_PARAMETROS) -> Parametros:
    """Lee el archivo de parámetros.

    Args:
        ruta: el TOML.

    Returns:
        El documento.
    """
    with ruta.open("rb") as archivo:
        return tomllib.load(archivo)
