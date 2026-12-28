"""Genera el sector de muestra: un trimestre de ventas de una cadena ficticia.

Entradas  : la semilla (``--semilla``); no lee archivos.
Salidas   : ``datos/muestra/{calendario,venta}.parquet``, una fila por día y por venta, y
            ``generadores/muestra/manifiesto.json``.
Ejecución : ``.venv/Scripts/python -m generadores.muestra``; reejecutable, reescribe la salida.
"""

import argparse
import logging
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow as pa

from generadores.comun.azar import crear_azar
from generadores.comun.calendario import construir_calendario
from generadores.comun.salida import Tabla, escribir_sector

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATOS = RAIZ / "datos" / "muestra"
RUTA_MANIFIESTO = Path(__file__).resolve().parent / "manifiesto.json"
SEMILLA = 20261207
DESDE = date(2026, 1, 1)
HASTA = date(2026, 3, 31)
CANTIDAD_VENTAS = 1_000
CANTIDAD_TIENDAS = 5
MONTO_MINIMO_CENTIMOS = 500
MONTO_MAXIMO_CENTIMOS = 50_000

logger = logging.getLogger(__name__)


def generar_ventas(semilla: int, ids_fecha: pa.Array) -> pa.Table:
    """Genera las ventas del trimestre.

    Args:
        semilla: semilla del sector.
        ids_fecha: claves del calendario.

    Returns:
        Una fila por venta, con el monto en soles a dos decimales.
    """
    dias = crear_azar(semilla, "venta.fecha").integers(0, len(ids_fecha), CANTIDAD_VENTAS)
    tiendas = crear_azar(semilla, "venta.tienda").integers(
        1, CANTIDAD_TIENDAS + 1, CANTIDAD_VENTAS
    )
    # Los céntimos se sortean como enteros: ningún monto pasa por coma flotante.
    centimos = crear_azar(semilla, "venta.monto").integers(
        MONTO_MINIMO_CENTIMOS, MONTO_MAXIMO_CENTIMOS, CANTIDAD_VENTAS
    )
    return pa.table(
        {
            "IdVenta": pa.array(range(1, CANTIDAD_VENTAS + 1), pa.int32()),
            "IdFecha": ids_fecha.take(pa.array(dias)),
            "IdTienda": pa.array(tiendas, pa.int16()),
            "MontoVenta": pa.array(
                [Decimal(int(valor)).scaleb(-2) for valor in centimos], pa.decimal128(12, 2)
            ),
        }
    )


def generar(semilla: int, carpeta: Path, ruta_manifiesto: Path) -> dict:
    """Genera las tablas y el manifiesto del sector.

    Args:
        semilla: semilla del sector.
        carpeta: destino de los Parquet.
        ruta_manifiesto: destino del manifiesto.

    Returns:
        El manifiesto.
    """
    calendario = construir_calendario(DESDE, HASTA)
    ventas = generar_ventas(semilla, calendario["IdFecha"].combine_chunks())
    totales = {
        "cantidad_ventas": ventas.num_rows,
        "monto_ventas": sum(ventas["MontoVenta"].to_pylist(), Decimal("0.00")),
    }
    tablas = [
        Tabla("calendario", calendario, ["IdFecha"]),
        Tabla("venta", ventas, ["IdVenta"]),
    ]
    return escribir_sector("muestra", semilla, tablas, totales, carpeta, ruta_manifiesto)


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: genera el sector de muestra.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al terminar.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--semilla", type=int, default=SEMILLA)
    parser.add_argument("--salida", type=Path, default=CARPETA_DATOS)
    parser.add_argument("--manifiesto", type=Path, default=RUTA_MANIFIESTO)
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    manifiesto = generar(opciones.semilla, opciones.salida, opciones.manifiesto)
    logger.info("Generados %d archivos del sector muestra", len(manifiesto["archivos"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
