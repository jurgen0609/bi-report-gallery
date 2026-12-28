"""Genera el sector minería: producción de mina de Minera Cuprandes en 27 turnos.

Entradas  : ``generadores/mineria/parametros.toml`` y la semilla (``--semilla``).
Salidas   : ``datos/mineria/*.parquet``, las dimensiones y los hechos del reporte;
            ``datos/mineria/origen/``, lo mismo como lo emitiría la mina; y
            ``manifiesto.json`` y ``manifiesto_origen.json``, con huellas y cifras de control.
Ejecución : ``.venv/Scripts/python -m generadores.mineria``; reejecutable, reescribe la salida.
"""

import argparse
import logging
from pathlib import Path

import pyarrow as pa

from generadores.comun.salida import Tabla, escribir_sector
from generadores.mineria.cifras import calcular_cifras, calcular_rangos
from generadores.mineria.dimensiones import construir_dimensiones, construir_plan, listar_turnos
from generadores.mineria.eventos import programar_periodo
from generadores.mineria.hechos import construir_hechos
from generadores.mineria.origen import NOMBRE_MANIFIESTO, escribir_origen
from generadores.mineria.parametros import Parametros, cargar_parametros
from generadores.mineria.simulacion import SimulacionTurno

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATOS = RAIZ / "datos" / "mineria"
RUTA_MANIFIESTO = Path(__file__).resolve().parent / "manifiesto.json"
CLAVES = {
    "turno": ["IdTurno"],
    "hora": ["IdHora"],
    "equipo": ["IdEquipo"],
    "categoria": ["IdCategoria"],
    "causa": ["IdCausa"],
    "destino": ["IdDestino"],
    "regla": ["IdRegla"],
    "plan_hora": ["IdTurno", "IdHora", "IdPala"],
    "ciclo": ["IdTurno", "IdEquipo", "FechaHoraInicioCarga"],
    "estado": ["IdTurno", "IdEquipo", "FechaHoraInicio"],
}

logger = logging.getLogger(__name__)


def construir_tablas(parametros: Parametros, semilla: int) -> dict[str, pa.Table]:
    """Simula cada turno y construye todas las tablas del sector.

    Args:
        parametros: los parámetros.
        semilla: semilla del sector.

    Returns:
        Cada tabla por su nombre.
    """
    turnos = listar_turnos(parametros)
    ventanas = programar_periodo(parametros, turnos, semilla)
    resultados = {
        turno.id: SimulacionTurno(parametros, turno, ventanas[turno.id], semilla).simular()
        for turno in turnos
    }
    return {
        **construir_dimensiones(parametros, turnos),
        "plan_hora": construir_plan(parametros, turnos),
        **construir_hechos(parametros, turnos, resultados),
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
        "mineria",
        semilla,
        [Tabla(nombre, datos, CLAVES[nombre]) for nombre, datos in tablas.items()],
        calcular_cifras(parametros, tablas),
        carpeta,
        ruta_manifiesto,
        extras={"rangos": calcular_rangos(parametros)},
    )


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: genera el sector minería.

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
    origen = escribir_origen(
        opciones.salida,
        opciones.salida / "origen",
        cargar_parametros(),
        opciones.semilla,
        opciones.manifiesto.with_name(NOMBRE_MANIFIESTO),
    )
    logger.info("Escritas %d lecturas en el origen", origen["cuentas"]["lecturas"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
