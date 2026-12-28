"""Deja constancia de la única corrida sobre la prueba y frena una que dé otra huella.

Entradas  : ``registro_prueba.json``, el repo git y la huella de las predicciones.
Salidas   : el registro con fecha, commit y huella, escrito una sola vez.
"""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from ml.desercion import ParadaModeloError

# Lo que decide las predicciones: con cambios sin commit, el registro no tendría su commit.
RUTAS_CODIGO = ("ml", "generadores", "transformacion", "pyproject.toml", "restricciones.txt")


def leer_commit(raiz: Path) -> str:
    """Devuelve el commit del código, que la primera corrida exige sin cambios pendientes.

    Args:
        raiz: raíz del repo.

    Returns:
        El hash de ``HEAD``.

    Raises:
        ParadaModeloError: si hay cambios sin commit en lo que decide las predicciones.
    """
    pendientes = subprocess.run(
        ["git", "status", "--porcelain", "--", *RUTAS_CODIGO],
        cwd=raiz,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    if pendientes:
        raise ParadaModeloError(f"La prueba no se abre con código sin commit:\n{pendientes}")
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=raiz, capture_output=True, text=True, check=True
    ).stdout.strip()


def exigir_huella(ruta: Path, huella: str) -> None:
    """Exige que una corrida posterior dé las mismas predicciones que la registrada.

    Args:
        ruta: el registro.
        huella: sha256 de las predicciones de esta corrida.

    Raises:
        ParadaModeloError: si la huella es distinta.
    """
    registrada = json.loads(ruta.read_text(encoding="utf-8"))["huella"]
    if registrada != huella:
        raise ParadaModeloError(
            f"Las predicciones cambiaron: registro {registrada}, esta corrida {huella}"
        )


def registrar(ruta: Path, commit: str, huella: str) -> None:
    """Escribe el registro de la corrida sobre la prueba.

    Args:
        ruta: el registro, que todavía no existe.
        commit: hash del código que corrió.
        huella: sha256 de las predicciones.
    """
    registro = {
        "fecha": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": commit,
        "huella": huella,
    }
    ruta.write_text(json.dumps(registro, indent=2) + "\n", encoding="utf-8", newline="")
