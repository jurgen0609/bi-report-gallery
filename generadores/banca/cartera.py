"""Construye la cartera: saldos del banco por mes y su foto mensual agregada.

Entradas  : la calibración, las metas C4 y C5, la red de agencias y la semilla.
Salidas   : los saldos por mes y producto, y la tabla cartera; una fila por mes, ejecutivo,
            producto, segmento y estado, con su agencia.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pyarrow as pa

from generadores.banca.calibracion import MES_CORTE, MESES_REALES, Calibracion, Metas
from generadores.banca.cubo import CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS, calcular_id_mes
from generadores.banca.dimensiones import Red
from generadores.comun.azar import crear_azar, repartir_a_la_mayor
from generadores.comun.salida import armar_decimal

ESTADOS = ("Vigente", "Refinanciado", "Vencido", "Judicial")
# Dispersión de cada estado entre celdas: la mora se concentra más que el saldo sano.
DISPERSION_ESTADO = (0.15, 0.8, 0.8, 0.8)
# Peso de cada estado al repartir las provisiones de un producto.
PESO_PROVISIONES = (0.01, 0.2, 1.0, 1.0)
SOLES_POR_UNIDAD = 100
MESES_CON_SALDO = MES_CORTE + 1


@dataclass(frozen=True)
class Saldos:
    """Saldos del banco por mes y producto, en unidades de 100 soles (meses 0 a 21 por 4).

    Attributes:
        total: colocaciones.
        atrasada: cartera vencida más judicial.
        judicial: parte de la atrasada en cobranza judicial.
        refinanciado: saldo refinanciado.
        castigos: créditos castigados en el mes.
        provisiones: saldo de provisiones.
    """

    total: np.ndarray
    atrasada: np.ndarray
    judicial: np.ndarray
    refinanciado: np.ndarray
    castigos: np.ndarray
    provisiones: np.ndarray


@dataclass(frozen=True)
class Cartera:
    """La foto mensual y los agregados con que se reparte el estado de resultados.

    Attributes:
        tabla: el hecho.
        saldo_agencia: colocaciones por mes, agencia y producto.
        atrasada_agencia: cartera atrasada por mes, agencia y producto.
    """

    tabla: pa.Table
    saldo_agencia: np.ndarray
    atrasada_agencia: np.ndarray


def parametro_por_producto(calibracion: Calibracion, nombre: str) -> np.ndarray:
    """Junta un parámetro de los cuatro productos.

    Args:
        calibracion: la calibración.
        nombre: clave del parámetro.

    Returns:
        Un valor por producto.
    """
    return np.array([producto[nombre] for producto in calibracion.productos], dtype=float)


def construir_saldos(calibracion: Calibracion, metas: Metas) -> Saldos:
    """Fija los saldos de cada mes a partir del saldo de corte y las series del BCRP.

    El saldo total retrocede desde C4 con la tasa mensual de crecimiento, y la morosidad de cada
    mes es la serie del BCRP; en el corte, la cartera atrasada es la cifra C5.

    Args:
        calibracion: la calibración.
        metas: las cifras a alcanzar.

    Returns:
        Los saldos.
    """
    total = np.zeros(MESES_CON_SALDO, dtype=np.int64)
    total[MES_CORTE] = metas.colocaciones_corte
    for mes in reversed(MESES_REALES):
        crecimiento = float(calibracion.serie_del_mes("PN07728EM", mes))
        total[mes - 1] = round(total[mes] / (1 + crecimiento / 100))
    avance = np.linspace(0, 1, MESES_CON_SALDO)[:, None]
    mix_inicial = parametro_por_producto(calibracion, "mix_inicial")
    mix = mix_inicial + avance * (parametro_por_producto(calibracion, "mix_final") - mix_inicial)
    saldo = np.stack([repartir_a_la_mayor(int(t), m) for t, m in zip(total, mix, strict=True)])

    atrasada_total = [
        round(total[mes] * float(calibracion.serie_del_mes("PN07746EM", mes)) / 100)
        for mes in range(MESES_CON_SALDO)
    ]
    atrasada_total[MES_CORTE] = metas.atrasada_corte
    relativa = parametro_por_producto(calibracion, "morosidad_relativa")
    atrasada = np.stack(
        [
            repartir_a_la_mayor(int(a), saldo[mes] * relativa)
            for mes, a in enumerate(atrasada_total)
        ]
    )
    judicial, castigos = transitar_estados(calibracion, atrasada)

    cartera = calibracion.datos["cartera"]
    cobertura = np.linspace(
        cartera["cobertura_inicial"], cartera["cobertura_final"], MESES_CON_SALDO
    )
    provisiones = np.stack(
        [
            repartir_a_la_mayor(round(a * c), atrasada[mes].astype(float))
            for mes, (a, c) in enumerate(zip(atrasada_total, cobertura, strict=True))
        ]
    )
    refinanciado = np.rint(saldo * cartera["refinanciado"]).astype(np.int64)
    return Saldos(saldo, atrasada, judicial, refinanciado, castigos, provisiones)


def transitar_estados(
    calibracion: Calibracion, atrasada: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Mueve la cartera atrasada entre vencido y judicial y calcula los castigos.

    Cada mes una parte del vencido pasa a judicial y una parte del judicial se castiga.

    Args:
        calibracion: la calibración, con las tasas de transición por producto.
        atrasada: cartera atrasada por mes y producto.

    Returns:
        El saldo judicial y los castigos, por mes y producto.
    """
    a_judicial = parametro_por_producto(calibracion, "a_judicial")
    castigo = parametro_por_producto(calibracion, "castigo")
    judicial = np.zeros_like(atrasada)
    castigos = np.zeros_like(atrasada)
    judicial[0] = np.rint(atrasada[0] * calibracion.datos["cartera"]["judicial_inicial"])
    for mes in range(1, len(atrasada)):
        castigos[mes] = np.rint(judicial[mes - 1] * castigo)
        vencido = atrasada[mes - 1] - judicial[mes - 1]
        siguiente = judicial[mes - 1] - castigos[mes] + np.rint(vencido * a_judicial)
        judicial[mes] = np.minimum(siguiente, atrasada[mes])
    return judicial, castigos


def listar_celdas(calibracion: Calibracion, red: Red, producto: int) -> Mapping[str, np.ndarray]:
    """Lista las combinaciones de agencia, ejecutivo y segmento que tienen un producto.

    Args:
        calibracion: la calibración.
        red: la red.
        producto: posición del producto.

    Returns:
        Las columnas ``agencia``, ``ejecutivo``, ``segmento`` y ``peso``, una fila por celda.
    """
    parametros = calibracion.productos[producto]
    ejecutivos = red.ejecutivos[producto][1:]
    pesos = red.peso_ejecutivo[producto][1:]
    segmentos = np.array(parametros["segmentos"])
    peso_segmento = np.array(parametros["peso_segmento"])
    agencias, por_agencia = ejecutivos.shape
    peso = (
        red.peso_producto[1:, producto, None, None]
        * (pesos / pesos.sum(axis=1, keepdims=True))[:, :, None]
        * peso_segmento[None, None, :]
    )
    return {
        "agencia": np.repeat(np.arange(1, agencias + 1), por_agencia * len(segmentos)),
        "ejecutivo": np.repeat(ejecutivos.ravel(), len(segmentos)),
        "segmento": np.tile(segmentos, agencias * por_agencia),
        "peso": peso.ravel(),
    }


def repartir_estados(
    saldos: Saldos, mes: int, producto: int, pesos: list[np.ndarray]
) -> tuple[np.ndarray, np.ndarray]:
    """Reparte el saldo y las provisiones de un producto y mes entre celdas y estados.

    Args:
        saldos: los saldos del banco.
        mes: posición en el eje.
        producto: posición del producto.
        pesos: peso de cada celda en cada estado.

    Returns:
        Saldo y provisiones, cada uno de forma (estados, celdas).
    """
    vencido = saldos.atrasada[mes, producto] - saldos.judicial[mes, producto]
    vigente = (
        saldos.total[mes, producto]
        - saldos.atrasada[mes, producto]
        - saldos.refinanciado[mes, producto]
    )
    totales = (
        vigente,
        saldos.refinanciado[mes, producto],
        vencido,
        saldos.judicial[mes, producto],
    )
    saldo = np.stack([repartir_a_la_mayor(int(t), p) for t, p in zip(totales, pesos, strict=True)])
    peso_provisiones = saldo * np.array(PESO_PROVISIONES)[:, None]
    provisiones = repartir_a_la_mayor(
        int(saldos.provisiones[mes, producto]), peso_provisiones.ravel()
    )
    return saldo, provisiones.reshape(saldo.shape)


def construir_cartera(calibracion: Calibracion, saldos: Saldos, red: Red, semilla: int) -> Cartera:
    """Arma la foto mensual por celda y estado, y sus agregados por agencia.

    Args:
        calibracion: la calibración.
        saldos: los saldos del banco.
        red: la red.
        semilla: semilla del sector.

    Returns:
        La cartera.
    """
    forma = (MESES_CON_SALDO, CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS)
    saldo_agencia = np.zeros(forma, dtype=np.int64)
    atrasada_agencia = np.zeros(forma, dtype=np.int64)
    partes: dict[str, list[np.ndarray]] = {}
    for producto, parametros in enumerate(calibracion.productos):
        celdas = listar_celdas(calibracion, red, producto)
        azar = crear_azar(semilla, f"cartera.{producto}")
        cantidad = len(celdas["agencia"])
        fijos = [celdas["peso"] * azar.lognormal(0.0, s, cantidad) for s in DISPERSION_ESTADO]
        for mes in MESES_REALES:
            pesos = [fijo * azar.uniform(0.95, 1.05, cantidad) for fijo in fijos]
            saldo, provisiones = repartir_estados(saldos, mes, producto, pesos)
            np.add.at(saldo_agencia[mes, :, producto], celdas["agencia"], saldo.sum(axis=0))
            np.add.at(atrasada_agencia[mes, :, producto], celdas["agencia"], saldo[2:].sum(axis=0))
            estado, celda = np.nonzero(saldo)
            creditos = np.rint(
                saldo[estado, celda] * SOLES_POR_UNIDAD / parametros["ticket_cartera"]
            )
            filas = {
                "IdFecha": np.full(len(celda), calcular_id_mes(mes)),
                "IdAgencia": celdas["agencia"][celda],
                "IdEjecutivo": celdas["ejecutivo"][celda],
                "IdProducto": np.full(len(celda), producto + 1),
                "IdSegmento": celdas["segmento"][celda],
                "Estado": estado,
                "Saldo": saldo[estado, celda],
                "NumeroCreditos": np.maximum(creditos, 1),
                "SaldoProvisiones": provisiones[estado, celda],
            }
            for nombre, valores in filas.items():
                partes.setdefault(nombre, []).append(valores)
    columnas = {nombre: np.concatenate(valores) for nombre, valores in partes.items()}
    return Cartera(armar_tabla(columnas), saldo_agencia, atrasada_agencia)


def armar_tabla(columnas: Mapping[str, np.ndarray]) -> pa.Table:
    """Da su tipo a las columnas de la cartera.

    Args:
        columnas: los valores, con los montos en unidades y el estado como posición.

    Returns:
        La tabla.
    """
    estado = pa.array(ESTADOS).take(pa.array(columnas["Estado"]))
    return pa.table(
        {
            "IdFecha": pa.array(columnas["IdFecha"], pa.int32()),
            "IdAgencia": pa.array(columnas["IdAgencia"], pa.int16()),
            "IdEjecutivo": pa.array(columnas["IdEjecutivo"], pa.int16()),
            "IdProducto": pa.array(columnas["IdProducto"], pa.int8()),
            "IdSegmento": pa.array(columnas["IdSegmento"], pa.int8()),
            "Estado": estado,
            "Saldo": armar_decimal(columnas["Saldo"], 18, 4),
            "NumeroCreditos": pa.array(columnas["NumeroCreditos"].astype(np.int32), pa.int32()),
            "SaldoProvisiones": armar_decimal(columnas["SaldoProvisiones"], 18, 4),
        }
    )
