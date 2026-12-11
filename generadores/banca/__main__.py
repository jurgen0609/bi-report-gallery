"""Genera el sector banca: el banco ficticio Plenabank de 2025 al corte de setiembre de 2026.

Entradas  : ``generadores/banca/calibracion.toml`` y la semilla (``--semilla``).
Salidas   : ``datos/banca/*.parquet``, las dimensiones y los hechos de los reportes, y
            ``generadores/banca/manifiesto.json`` con huellas, cifras de control y rangos. Las de
            Finanzas van en ``totales``; las de Comercial, en ``totales_comercial`` (C1 a C8)
            y ``totales_embudo`` (C10 a C14).
Ejecución : ``.venv/Scripts/python -m generadores.banca``; reejecutable, reescribe la salida.
"""

import argparse
import logging
from pathlib import Path

import numpy as np
import pyarrow as pa

from generadores.banca.calibracion import (
    MESES_REALES,
    Calibracion,
    cargar_calibracion,
    derivar_metas,
)
from generadores.banca.cartera import construir_cartera, construir_saldos
from generadores.banca.cifras import calcular_cifras, calcular_rangos
from generadores.banca.cifras_comercial import calcular_cifras_comercial
from generadores.banca.cifras_embudo import calcular_cifras_embudo
from generadores.banca.cubo import RANURAS_META, RANURAS_RESULTADO, extraer_filas
from generadores.banca.desembolsos import construir_desembolsos
from generadores.banca.dimensiones import (
    ID_FC,
    ID_PL,
    construir_agencias,
    construir_catalogos,
    construir_ejecutivos,
    construir_fechas,
    construir_red,
    listar_dias_habiles,
)
from generadores.banca.estado_resultados import armar_supuestos_reales, construir_real
from generadores.banca.plan import (
    MESES_FORECAST,
    MESES_PLAN,
    construir_forecast,
    construir_patrimonio,
    construir_plan,
)
from generadores.banca.solicitudes import construir_parametros, construir_solicitudes
from generadores.comun.salida import Tabla, armar_decimal, escribir_sector, formatear_totales

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DATOS = RAIZ / "datos" / "banca"
RUTA_MANIFIESTO = Path(__file__).resolve().parent / "manifiesto.json"
CLAVES = {
    "calendario": ["IdFecha"],
    "agencia": ["IdAgencia"],
    "producto": ["IdProducto"],
    "segmento": ["IdSegmento"],
    "ejecutivo": ["IdEjecutivo"],
    "rubro": ["IdRubro"],
    "escenario": ["IdEscenario"],
    "desembolso": ["IdDesembolso"],
    "cartera": ["IdFecha", "IdEjecutivo", "IdProducto", "IdSegmento", "Estado"],
    "resultado": ["IdFecha", "IdAgencia", "IdProducto", "IdRubro"],
    "plan": ["IdFecha", "IdEscenario", "IdAgencia", "IdProducto", "IdRubro"],
    "patrimonio": ["IdFecha", "IdEscenario"],
    "solicitud": ["IdSolicitud"],
    "parametro_solicitud": ["IdProducto"],
}

logger = logging.getLogger(__name__)


def armar_hecho_mensual(filas: dict[str, np.ndarray], escenario: int | None = None) -> pa.Table:
    """Da su tipo a las filas de un cubo.

    Args:
        filas: columnas de ``extraer_filas``.
        escenario: clave del escenario, si el hecho la lleva.

    Returns:
        La tabla.
    """
    columnas = {
        "IdFecha": pa.array(filas["IdFecha"], pa.int32()),
        "IdAgencia": pa.array(filas["IdAgencia"], pa.int16()),
        "IdProducto": pa.array(filas["IdProducto"], pa.int8()),
        "IdRubro": pa.array(filas["IdRubro"], pa.int8()),
    }
    if escenario is not None:
        columnas["IdEscenario"] = pa.array(np.full(len(filas["IdFecha"]), escenario), pa.int8())
    columnas["Monto"] = armar_decimal(filas["Unidades"], 18, 4)
    return pa.table(columnas)


def construir_tablas(calibracion: Calibracion, semilla: int) -> dict[str, pa.Table]:
    """Construye todas las tablas del sector.

    Args:
        calibracion: la calibración.
        semilla: semilla del sector.

    Returns:
        Cada tabla por su nombre.
    """
    metas = derivar_metas(calibracion)
    red = construir_red(calibracion, semilla)
    saldos = construir_saldos(calibracion, metas)
    cartera = construir_cartera(calibracion, saldos, red, semilla)
    desembolsos = construir_desembolsos(
        calibracion, red, listar_dias_habiles(calibracion), semilla
    )
    supuestos = armar_supuestos_reales(calibracion, metas, saldos)
    real = construir_real(calibracion, supuestos, cartera, red, desembolsos.monto_agencia)
    plan = construir_plan(calibracion, saldos, real)
    forecast = construir_forecast(real, plan)
    todas = RANURAS_RESULTADO + RANURAS_META
    hecho_plan = pa.concat_tables(
        [
            armar_hecho_mensual(extraer_filas(plan, MESES_PLAN, todas), ID_PL),
            armar_hecho_mensual(extraer_filas(forecast, MESES_FORECAST, todas), ID_FC),
        ]
    )
    return {
        "calendario": construir_fechas(calibracion),
        "agencia": construir_agencias(calibracion),
        "ejecutivo": construir_ejecutivos(red),
        **construir_catalogos(calibracion),
        "desembolso": desembolsos.tabla,
        "cartera": cartera.tabla,
        "resultado": armar_hecho_mensual(extraer_filas(real, MESES_REALES, RANURAS_RESULTADO)),
        "plan": hecho_plan,
        "patrimonio": construir_patrimonio(
            metas, real, plan, forecast, calibracion.datos["patrimonio"]["mes_dividendo"]
        ),
        "solicitud": construir_solicitudes(calibracion, desembolsos.tabla, semilla),
        "parametro_solicitud": construir_parametros(calibracion),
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
    calibracion = cargar_calibracion()
    tablas = construir_tablas(calibracion, semilla)
    embudo = calcular_cifras_embudo(
        tablas["solicitud"], tablas["calendario"], calibracion.datos["solicitud"]["producto"]
    )
    return escribir_sector(
        "banca",
        semilla,
        [Tabla(nombre, datos, CLAVES[nombre]) for nombre, datos in tablas.items()],
        calcular_cifras(tablas),
        carpeta,
        ruta_manifiesto,
        extras={
            "rangos": calcular_rangos(calibracion),
            "totales_embudo": formatear_totales(embudo),
            "totales_comercial": formatear_totales(calcular_cifras_comercial(tablas)),
        },
    )


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: genera el sector banca.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al terminar.
    """
    semilla = cargar_calibracion().datos["sector"]["semilla"]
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
