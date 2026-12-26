"""Genera el sector salud: retención del personal de enfermería del Hospital Arvenia.

Entradas  : ``generadores/salud/parametros.toml`` y la semilla (``--semilla``).
Salidas   : ``datos/salud/*.parquet``, con los catálogos, los datos limpios, las cargas del origen
            y sus errores, y ``generadores/salud/manifiesto.json`` con huellas y cifras de control.
Ejecución : ``.venv/Scripts/python -m generadores.salud``; reejecutable, reescribe la salida.
"""

import argparse
import logging
from pathlib import Path

import pyarrow as pa

from generadores.comun.salida import Tabla, escribir_sector
from generadores.salud.cifras import calcular_cifras, calcular_rangos
from generadores.salud.contratos import construir_contratos
from generadores.salud.dimensiones import construir_dimensiones
from generadores.salud.errores import armar_cargas, sembrar_errores
from generadores.salud.movimientos import simular_historia
from generadores.salud.parametros import Parametros, cargar_parametros
from generadores.salud.tablas import construir_errores, construir_limpias, construir_origen

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATOS = RAIZ / "datos" / "salud"
RUTA_MANIFIESTO = Path(__file__).resolve().parent / "manifiesto.json"
CLAVES = {
    "servicio": ["IdServicio"],
    "grupo": ["IdGrupo"],
    "motivo": ["IdMotivo"],
    "tipo_contrato": ["IdTipoContrato"],
    "antiguedad": ["IdAntiguedad"],
    "calendario": ["IdFecha"],
    "persona": ["CodigoPersona"],
    "contrato": ["IdContrato", "FechaInicio"],
    "plaza": ["IdPlaza"],
    "carga_persona": ["FechaCarga", "NumeroFila"],
    "carga_contrato": ["FechaCarga", "NumeroFila"],
    "carga_plaza": ["FechaCarga", "NumeroFila"],
    "error": ["IdError"],
}

# Secciones de los parámetros que el manifiesto congela junto con las cifras.
CALIBRACION = ("salida", "multiplicador", "reparto_motivo", "cobertura")

logger = logging.getLogger(__name__)


def construir_tablas(parametros: Parametros, semilla: int) -> dict[str, pa.Table]:
    """Simula la historia y construye todas las tablas del sector.

    Args:
        parametros: los parámetros.
        semilla: semilla del sector.

    Returns:
        Cada tabla por su nombre.
    """
    personas, plazas = simular_historia(parametros, semilla)
    contratos = construir_contratos(parametros, personas)
    cargas = armar_cargas(parametros, personas, contratos, plazas)
    errores = sembrar_errores(parametros, semilla, cargas)
    return {
        **construir_dimensiones(parametros),
        **construir_limpias(personas, contratos, plazas),
        **construir_origen(cargas),
        "error": construir_errores(errores),
    }


def generar(semilla: int, carpeta: Path, ruta_manifiesto: Path) -> dict:
    """Genera las tablas y el manifiesto del sector.

    Args:
        semilla: semilla del sector.
        carpeta: destino de los Parquet.
        ruta_manifiesto: destino del manifiesto.

    Returns:
        El manifiesto.
    """
    parametros = cargar_parametros()
    tablas = construir_tablas(parametros, semilla)
    return escribir_sector(
        "salud",
        semilla,
        [Tabla(nombre, datos, CLAVES[nombre]) for nombre, datos in tablas.items()],
        calcular_cifras(parametros, tablas),
        carpeta,
        ruta_manifiesto,
        extras={
            "rangos": calcular_rangos(parametros),
            "calibracion": {clave: parametros[clave] for clave in CALIBRACION},
        },
    )


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: genera el sector salud.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al terminar.
    """
    semilla = cargar_parametros()["sector"]["semilla"]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--semilla", type=int, default=semilla)
    parser.add_argument("--salida", type=Path, default=CARPETA_DATOS)
    parser.add_argument("--manifiesto", type=Path, default=RUTA_MANIFIESTO)
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    manifiesto = generar(opciones.semilla, opciones.salida, opciones.manifiesto)
    for archivo in manifiesto["archivos"]:
        logger.info("Escritas %d filas en %s", archivo["filas"], archivo["nombre"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
