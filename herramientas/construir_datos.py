"""Genera los datos de cada sector, corre el modelo de deserción y construye el gold con dbt.

Entradas  : los paquetes ``generadores/<sector>``, ``ml/desercion`` y ``transformacion/``.
Salidas   : ``datos/<sector>/``, ``gold/<carpeta>/``, los manifiestos de cada generador y del
            modelo, el del origen de la mina y la huella de cada carpeta de gold en
            ``transformacion/huellas/``.
Ejecución : ``.venv/Scripts/python -m herramientas.construir_datos``; reejecutable.
"""

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

import pyarrow.parquet as pq

from generadores.comun.salida import calcular_sha256

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_PROYECTO = "transformacion"
CARPETA_HUELLAS = f"{CARPETA_PROYECTO}/huellas"
MANIFIESTO_MODELO = "ml/desercion/manifiesto.json"
# El origen de la mina tiene el suyo: sus archivos no son tablas del reporte.
MANIFIESTO_ORIGEN_MINA = "generadores/mineria/manifiesto_origen.json"
# Lo que el modelo lee de la base: se crea antes de correrlo.
MODELOS_PREVIOS_AL_ML = ("stg_alumno", "educacion_dim_carrera")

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


def escribir_huellas(raiz: Path) -> None:
    """Escribe, por carpeta de gold, las filas y el sha256 de cada Parquet.

    Las huellas se versionan: una reconstrucción que cambia el gold se ve en el diff.

    Args:
        raiz: raíz del repo.
    """
    destino = raiz / CARPETA_HUELLAS
    destino.mkdir(parents=True, exist_ok=True)
    for carpeta in listar_carpetas_gold(raiz):
        archivos = [
            {
                "nombre": ruta.name,
                "filas": pq.read_metadata(ruta).num_rows,
                "sha256": calcular_sha256(ruta),
            }
            for ruta in sorted((raiz / "gold" / carpeta).glob("*.parquet"))
        ]
        texto = json.dumps({"carpeta": carpeta, "archivos": archivos}, indent=2) + "\n"
        (destino / f"{carpeta}.json").write_text(texto, encoding="utf-8", newline="")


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


def listar_comandos(raiz: Path) -> list[list[str]]:
    """Arma los pasos de la construcción, en orden.

    Args:
        raiz: raíz del repo.

    Returns:
        Los generadores, los modelos que el ML lee, el ML y ``dbt build``.
    """
    comandos = [
        [sys.executable, "-m", f"generadores.{sector}"] for sector in listar_sectores(raiz)
    ]
    comandos.append([*armar_comando_dbt("run"), "--select", *MODELOS_PREVIOS_AL_ML])
    comandos.append([sys.executable, "-m", "ml.desercion", "--etapa", "completa"])
    comandos.append(armar_comando_dbt("build"))
    return comandos


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: corre los generadores, el ML y ``dbt build``, y escribe las huellas.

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
    for comando in listar_comandos(RAIZ):
        codigo = subprocess.run(comando, cwd=RAIZ, check=False).returncode
        if codigo != 0:
            logger.error("No se pudo construir los datos: código de salida %d", codigo)
            return codigo
    escribir_huellas(RAIZ)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
