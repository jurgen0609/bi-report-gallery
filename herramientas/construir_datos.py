"""Genera los datos de cada sector y construye el gold con dbt.

Entradas  : los paquetes ``generadores/<sector>`` y el proyecto ``transformacion/``.
Salidas   : ``datos/<sector>/``, ``gold/<reporte>/`` y los manifiestos de cada generador.
Ejecución : ``.venv/Scripts/python -m herramientas.construir_datos``; reejecutable.
"""

import argparse
import logging
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_PROYECTO = "transformacion"

logger = logging.getLogger(__name__)


def listar_sectores(raiz: Path) -> list[str]:
    """Lista los sectores que tienen generador.

    Args:
        raiz: raíz del repo.

    Returns:
        Los nombres de las carpetas de ``generadores/`` con ``__main__.py``.
    """
    return sorted(ruta.parent.name for ruta in raiz.glob("generadores/*/__main__.py"))


def listar_carpetas_gold(raiz: Path) -> list[str]:
    """Lista las carpetas de ``gold/`` que los modelos externos necesitan.

    DuckDB no crea la carpeta de destino: cada carpeta de ``modelos/`` es un reporte.

    Args:
        raiz: raíz del repo.

    Returns:
        Los nombres de las carpetas de primer nivel de ``transformacion/modelos``.
    """
    modelos = raiz / CARPETA_PROYECTO / "modelos"
    return sorted(ruta.name for ruta in modelos.iterdir() if ruta.is_dir())


def armar_comando_dbt(orden: str, proyecto: str = CARPETA_PROYECTO) -> list[str]:
    """Arma la línea de comandos de dbt con el intérprete actual.

    Args:
        orden: subcomando, como ``build``.
        proyecto: carpeta del proyecto, que también tiene el perfil.

    Returns:
        El comando.
    """
    return [
        sys.executable, "-c", "from dbt.cli.main import cli; cli()", orden,
        "--project-dir", proyecto, "--profiles-dir", proyecto,
    ]  # fmt: skip


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: corre los generadores y ``dbt build``.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        El código de salida del primer paso que falla, o 0.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for carpeta in listar_carpetas_gold(RAIZ):
        (RAIZ / "gold" / carpeta).mkdir(parents=True, exist_ok=True)
    comandos = [
        [sys.executable, "-m", f"generadores.{sector}"] for sector in listar_sectores(RAIZ)
    ]
    comandos.append(armar_comando_dbt("build"))
    for comando in comandos:
        codigo = subprocess.run(comando, cwd=RAIZ, check=False).returncode
        if codigo != 0:
            logger.error("No se pudo construir los datos: código de salida %d", codigo)
            return codigo
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
