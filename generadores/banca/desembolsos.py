"""Genera los desembolsos de enero de 2025 a setiembre de 2026, en días hábiles.

Entradas  : la calibración, la red de agencias, los días hábiles de cada mes y la semilla.
Salidas   : la tabla desembolso, una fila por operación, y su monto por mes, agencia y producto.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc

from generadores.banca.calibracion import MESES, MESES_REALES, Calibracion
from generadores.banca.cubo import CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS
from generadores.banca.dimensiones import Red
from generadores.comun.azar import crear_azar
from generadores.comun.salida import armar_decimal

PERIODO_TASA = "2026-09"
PLAZO_CORTO_MESES = 12
SOLES_POR_UNIDAD = 100
DIGITOS_CODIGO = 7
VARIACION_CANTIDAD = 0.04


@dataclass(frozen=True)
class Desembolsos:
    """El hecho de desembolsos y su agregado mensual.

    Attributes:
        tabla: una fila por operación.
        monto_agencia: monto por mes, agencia y producto, en unidades de 100 soles.
    """

    tabla: pa.Table
    monto_agencia: np.ndarray


def sortear_lognormal(
    azar: np.random.Generator, parametros: Mapping, prefijo: str, cantidad: int
) -> np.ndarray:
    """Sortea una magnitud con su mediana, dispersión y límites declarados.

    Args:
        azar: el generador del producto.
        parametros: parámetros del producto.
        prefijo: ``ticket`` o ``plazo``.
        cantidad: número de operaciones.

    Returns:
        Los valores, acotados.
    """
    valores = azar.lognormal(
        np.log(parametros[f"{prefijo}_mediano"]), parametros[f"{prefijo}_dispersion"], cantidad
    )
    return np.clip(valores, parametros[f"{prefijo}_minimo"], parametros[f"{prefijo}_maximo"])


def sortear_tasas(
    calibracion: Calibracion, producto: int, azar: np.random.Generator, plazos: np.ndarray
) -> np.ndarray:
    """Sortea la tasa efectiva anual de cada operación alrededor de la serie de su plazo.

    Args:
        calibracion: la calibración.
        producto: posición del producto.
        azar: el generador del producto.
        plazos: plazo en meses de cada operación.

    Returns:
        La tasa en puntos porcentuales.
    """
    parametros = calibracion.datos["desembolso"]
    series = [
        float(calibracion.serie(codigo, PERIODO_TASA))
        for codigo in calibracion.productos[producto]["series_tasa"]
    ]
    if len(series) == 1:
        banda = parametros["banda_hipotecario"]
        return series[0] + azar.uniform(-banda, banda, len(plazos))
    base = np.where(plazos <= PLAZO_CORTO_MESES, series[0], series[1])
    ruido = parametros["ruido_tasa"]
    return base * (1 + azar.uniform(-ruido, ruido, len(plazos)))


def generar_mes(
    calibracion: Calibracion,
    red: Red,
    producto: int,
    mes: int,
    dias: list[int],
    azar: np.random.Generator,
) -> dict[str, np.ndarray]:
    """Genera las operaciones de un producto en un mes.

    Args:
        calibracion: la calibración.
        red: la red.
        producto: posición del producto.
        mes: posición en el eje.
        dias: claves de los días hábiles del mes.
        azar: el generador del producto.

    Returns:
        Las columnas, con el monto en unidades y la tasa en diezmilésimos de punto.
    """
    parametros = calibracion.productos[producto]
    estacionalidad = calibracion.datos["desembolso"][
        "estacionalidad_consumo" if parametros["nombre"] == "Consumo" else "estacionalidad_resto"
    ]
    variacion = azar.uniform(1 - VARIACION_CANTIDAD, 1 + VARIACION_CANTIDAD)
    cantidad = round(
        parametros["operaciones_mes"] * estacionalidad[MESES[mes].month - 1] * variacion
    )
    montos = sortear_lognormal(azar, parametros, "ticket", cantidad)
    plazos = np.rint(sortear_lognormal(azar, parametros, "plazo", cantidad)).astype(np.int64)
    tasas = sortear_tasas(calibracion, producto, azar, plazos)
    peso = red.peso_producto[:, producto]
    agencias = azar.choice(CANTIDAD_AGENCIAS, cantidad, p=peso / peso.sum())
    ejecutivos = red.ejecutivos[producto]
    columna = azar.integers(0, ejecutivos.shape[1], cantidad)
    return {
        "IdFecha": np.array(dias)[azar.integers(0, len(dias), cantidad)],
        "IdAgencia": agencias,
        "IdEjecutivo": ejecutivos[agencias, columna],
        "IdProducto": np.full(cantidad, producto + 1),
        "IdSegmento": azar.choice(
            parametros["segmentos"], cantidad, p=parametros["peso_segmento"]
        ),
        "Monto": np.rint(montos / SOLES_POR_UNIDAD).astype(np.int64),
        "TasaEfectivaAnual": np.rint(tasas * 10_000).astype(np.int64),
        "PlazoMeses": plazos,
    }


def construir_desembolsos(
    calibracion: Calibracion, red: Red, dias_habiles: list[list[int]], semilla: int
) -> Desembolsos:
    """Arma el hecho de desembolsos, numerado por fecha.

    Args:
        calibracion: la calibración.
        red: la red.
        dias_habiles: claves de los días hábiles de cada mes del eje.
        semilla: semilla del sector.

    Returns:
        El hecho y su agregado.
    """
    monto_agencia = np.zeros((len(MESES), CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS), dtype=np.int64)
    partes: list[dict[str, np.ndarray]] = []
    for producto in range(CANTIDAD_PRODUCTOS):
        azar = crear_azar(semilla, f"desembolso.{producto}")
        for mes in MESES_REALES:
            filas = generar_mes(calibracion, red, producto, mes, dias_habiles[mes], azar)
            np.add.at(monto_agencia[mes, :, producto], filas["IdAgencia"], filas["Monto"])
            partes.append(filas)
    columnas = {nombre: np.concatenate([p[nombre] for p in partes]) for nombre in partes[0]}
    orden = np.argsort(columnas["IdFecha"], kind="stable")
    columnas = {nombre: valores[orden] for nombre, valores in columnas.items()}
    return Desembolsos(armar_tabla(columnas), monto_agencia)


def armar_tabla(columnas: Mapping[str, np.ndarray]) -> pa.Table:
    """Da su tipo a las columnas y numera las operaciones.

    Args:
        columnas: los valores ya ordenados por fecha.

    Returns:
        La tabla.
    """
    ids = pa.array(np.arange(1, len(columnas["IdFecha"]) + 1), pa.int32())
    codigos = pc.binary_join_element_wise(
        "OP", pc.utf8_lpad(ids.cast(pa.string()), DIGITOS_CODIGO, "0"), ""
    )
    return pa.table(
        {
            "IdDesembolso": ids,
            "CodigoOperacion": codigos,
            "IdFecha": pa.array(columnas["IdFecha"], pa.int32()),
            "IdAgencia": pa.array(columnas["IdAgencia"], pa.int16()),
            "IdEjecutivo": pa.array(columnas["IdEjecutivo"], pa.int16()),
            "IdProducto": pa.array(columnas["IdProducto"], pa.int8()),
            "IdSegmento": pa.array(columnas["IdSegmento"], pa.int8()),
            "Monto": armar_decimal(columnas["Monto"], 18, 4),
            "TasaEfectivaAnual": armar_decimal(columnas["TasaEfectivaAnual"], 7, 4),
            "PlazoMeses": pa.array(columnas["PlazoMeses"], pa.int16()),
        }
    )
