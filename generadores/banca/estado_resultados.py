"""Construye el estado de resultados: sus totales primero y después su reparto.

Entradas  : la calibración, las metas C1 a C3, los saldos, la cartera, la red y los desembolsos.
Salidas   : el cubo AC de enero de 2025 a setiembre de 2026, con el resultado por agencia y
            producto y las metas reales (desembolsos, colocaciones y cartera atrasada).
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import numpy as np

from generadores.banca.calibracion import (
    ANIO_2025,
    ENE_SET_2025,
    ENE_SET_2026,
    MESES,
    MESES_REALES,
    OCT_DIC_2025,
    Calibracion,
    Metas,
)
from generadores.banca.cartera import Cartera, Saldos, parametro_por_producto
from generadores.banca.cubo import (
    CANTIDAD_AGENCIAS,
    CANTIDAD_PRODUCTOS,
    RANURA,
    SIN_PRODUCTO,
    crear_cubo,
)
from generadores.banca.dimensiones import ID_SEDE, Red
from generadores.comun.azar import repartir_a_la_mayor

LINEAS_GASTO = ("gastos_personal", "gastos_generales", "depreciacion")
# Estacionalidad de cada línea de gasto; la depreciación es pareja.
ESTACIONALIDAD_GASTO = {"gastos_personal": "personal", "gastos_generales": "generales"}
type BloqueGasto = tuple[range, Decimal, range]
type BloqueUtilidad = tuple[range, int]
type Pesos = Callable[[str, int], np.ndarray]


@dataclass(frozen=True)
class Supuestos:
    """Insumos de un escenario: sus saldos y sus parámetros de resultado.

    Attributes:
        saldo: colocaciones por mes y producto.
        provisiones: saldo de provisiones por mes y producto.
        castigos: castigos por mes y producto.
        rendimiento: tasa anual que rinde la cartera de cada producto, en puntos.
        fondeo: tasa interna de fondeo anual, en puntos.
        servicios: ingresos por servicios como fracción del margen de cada producto.
        gasto: bloques de eficiencia (meses, porcentaje, meses de la base acumulada).
        utilidad: bloques de utilidad (meses, utilidad que suman).
    """

    saldo: np.ndarray
    provisiones: np.ndarray
    castigos: np.ndarray
    rendimiento: np.ndarray
    fondeo: float
    servicios: np.ndarray
    gasto: Sequence[BloqueGasto]
    utilidad: Sequence[BloqueUtilidad]


@dataclass(frozen=True)
class Lineas:
    """Totales de cada línea antes de repartirlos, en magnitudes de 100 soles.

    Attributes:
        ingresos: ingresos financieros por mes y producto.
        costo: gastos financieros por mes y producto.
        provisiones: gasto en provisiones por mes y producto; negativo si se revierte.
        servicios: ingresos netos por servicios por mes y producto.
        gasto: gasto operativo por mes y línea.
        otros: otros ingresos y gastos por mes, con su signo.
        impuesto: impuesto a la renta por mes.
    """

    ingresos: np.ndarray
    costo: np.ndarray
    provisiones: np.ndarray
    servicios: np.ndarray
    gasto: np.ndarray
    otros: np.ndarray
    impuesto: np.ndarray


def aplicar_porcentaje(porcentaje: Decimal, base: int) -> int:
    """Calcula un porcentaje de un entero, redondeado con la mitad hacia arriba.

    Args:
        porcentaje: en puntos.
        base: la base.

    Returns:
        El resultado entero.
    """
    return int((porcentaje * base / 100).quantize(Decimal(1), ROUND_HALF_UP))


def calcular_gasto(
    calibracion: Calibracion, base: np.ndarray, bloques: Sequence[BloqueGasto]
) -> np.ndarray:
    """Fija el gasto operativo de cada bloque por su eficiencia y lo reparte por mes y línea.

    Args:
        calibracion: la calibración, con la estacionalidad y el reparto por línea.
        base: margen financiero bruto más servicios de cada mes.
        bloques: meses, porcentaje de eficiencia y meses de la base acumulada.

    Returns:
        El gasto por mes y línea, en el orden de ``LINEAS_GASTO``.
    """
    parametros = calibracion.datos["resultado"]
    peso_linea = [
        parametros["gasto_personal"],
        parametros["gasto_generales"],
        parametros["gasto_depreciacion"],
    ]
    gasto = np.zeros((len(MESES), len(LINEAS_GASTO)), dtype=np.int64)
    for meses, eficiencia, meses_base in bloques:
        total = aplicar_porcentaje(eficiencia, int(base[list(meses_base)].sum()))
        total -= int(gasto[list(meses_base)].sum())
        pesos = []
        for mes in meses:
            for linea, peso in zip(LINEAS_GASTO, peso_linea, strict=True):
                estacion = ESTACIONALIDAD_GASTO.get(linea)
                factor = (
                    calibracion.datos["estacionalidad"][estacion][MESES[mes].month - 1]
                    if estacion
                    else 1.0
                )
                pesos.append(peso * factor)
        reparto = repartir_a_la_mayor(total, np.array(pesos))
        gasto[list(meses)] = reparto.reshape(len(meses), len(LINEAS_GASTO))
    return gasto


def cerrar_utilidad(
    antes_de_otros: np.ndarray, bloques: Sequence[BloqueUtilidad], tasa_impuesto: Decimal
) -> tuple[np.ndarray, np.ndarray]:
    """Calcula otros ingresos y gastos e impuesto para que cada bloque sume su utilidad exacta.

    Args:
        antes_de_otros: resultado de cada mes antes de otros ingresos y gastos.
        bloques: meses y utilidad neta que suman.
        tasa_impuesto: en puntos.

    Returns:
        Otros ingresos y gastos (con signo) e impuesto (magnitud) por mes.

    Raises:
        ValueError: si algún mes queda con resultado antes de impuesto negativo.
    """
    otros = np.zeros(len(MESES), dtype=np.int64)
    impuesto = np.zeros(len(MESES), dtype=np.int64)
    for meses, utilidad in bloques:
        indices = list(meses)
        antes_de_impuesto = int(
            (Decimal(utilidad) / (1 - tasa_impuesto / 100)).quantize(Decimal(1), ROUND_HALF_UP)
        )
        resto = antes_de_impuesto - int(antes_de_otros[indices].sum())
        otros[indices] = repartir_a_la_mayor(resto, np.ones(len(indices)))
        resultado = antes_de_otros[indices] + otros[indices]
        impuesto[indices] = repartir_a_la_mayor(
            antes_de_impuesto - utilidad, resultado.astype(float)
        )
    return otros, impuesto


def calcular_lineas(calibracion: Calibracion, supuestos: Supuestos) -> Lineas:
    """Calcula los totales de cada línea de un escenario.

    Args:
        calibracion: la calibración.
        supuestos: saldos y parámetros del escenario.

    Returns:
        Las líneas; los meses sin bloque de utilidad quedan en cero.
    """
    meses = [mes for bloque, _ in supuestos.utilidad for mes in bloque]
    forma = (len(MESES), CANTIDAD_PRODUCTOS)
    ingresos, costo, provisiones, servicios = (np.zeros(forma, dtype=np.int64) for _ in range(4))
    for mes in meses:
        promedio = (supuestos.saldo[mes - 1] + supuestos.saldo[mes]) / 2
        ingresos[mes] = np.rint(promedio * supuestos.rendimiento / 1200)
        costo[mes] = np.rint(promedio * supuestos.fondeo / 1200)
        servicios[mes] = np.rint((ingresos[mes] - costo[mes]) * supuestos.servicios)
        cambio = supuestos.provisiones[mes] - supuestos.provisiones[mes - 1]
        provisiones[mes] = cambio + supuestos.castigos[mes]
    base = (ingresos - costo + servicios).sum(axis=1)
    gasto = calcular_gasto(calibracion, base, supuestos.gasto)
    antes_de_otros = base - provisiones.sum(axis=1) - gasto.sum(axis=1)
    tasa = Decimal(calibracion.datos["resultado"]["impuesto"])
    otros, impuesto = cerrar_utilidad(antes_de_otros, supuestos.utilidad, tasa)
    return Lineas(ingresos, costo, provisiones, servicios, gasto, otros, impuesto)


def escribir_lineas(cubo: np.ndarray, meses: Sequence[int], lineas: Lineas, pesos: Pesos) -> None:
    """Reparte las líneas en el cubo con su signo, conservando cada total.

    Args:
        cubo: destino.
        meses: posiciones del eje a escribir.
        lineas: los totales.
        pesos: dado el código de la línea y el mes, el peso de cada agencia y producto; de forma
            (121, 4) en las líneas por producto y (121, 5) en las de gasto.
    """
    por_producto = (
        ("ingresos_financieros", lineas.ingresos, 1),
        ("gastos_financieros", lineas.costo, -1),
        ("provisiones", lineas.provisiones, -1),
        ("ingresos_servicios", lineas.servicios, 1),
    )
    for mes in meses:
        for codigo, totales, signo in por_producto:
            peso = pesos(codigo, mes)
            for producto in range(CANTIDAD_PRODUCTOS):
                cubo[mes, :, producto, RANURA[codigo]] = signo * repartir_a_la_mayor(
                    int(totales[mes, producto]), peso[:, producto]
                )
        for posicion, codigo in enumerate(LINEAS_GASTO):
            peso = pesos(codigo, mes)
            reparto = repartir_a_la_mayor(int(lineas.gasto[mes, posicion]), peso.ravel())
            cubo[mes, :, :, RANURA[codigo]] = -reparto.reshape(peso.shape)
        cubo[mes, ID_SEDE, SIN_PRODUCTO, RANURA["otros_ingresos_gastos"]] = lineas.otros[mes]
        cubo[mes, ID_SEDE, SIN_PRODUCTO, RANURA["impuesto_renta"]] = -lineas.impuesto[mes]


def armar_pesos_reales(calibracion: Calibracion, cartera: Cartera, red: Red) -> Pesos:
    """Define cómo se reparte el real: por saldo, por atraso y, el gasto, también sin producto.

    Args:
        calibracion: la calibración.
        cartera: agregados por agencia.
        red: la red.

    Returns:
        La función de pesos de ``escribir_lineas``.
    """
    parametros = calibracion.datos["resultado"]
    sin_producto = parametros["gasto_sin_producto"]
    sede = parametros["gasto_sede"]
    agencias = red.peso_agencia / red.peso_agencia.sum()

    def pesos(codigo: str, mes: int) -> np.ndarray:
        if codigo == "provisiones":
            return cartera.atrasada_agencia[mes].astype(float)
        saldo = cartera.saldo_agencia[mes]
        if codigo not in LINEAS_GASTO:
            return saldo.astype(float)
        rejilla = np.zeros((CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS + 1))
        rejilla[:, :CANTIDAD_PRODUCTOS] = (1 - sin_producto) * saldo / saldo.sum()
        rejilla[:, SIN_PRODUCTO] = sin_producto * (1 - sede) * agencias
        rejilla[ID_SEDE, SIN_PRODUCTO] = sin_producto * sede
        return rejilla

    return pesos


def armar_supuestos_reales(calibracion: Calibracion, metas: Metas, saldos: Saldos) -> Supuestos:
    """Reúne los supuestos del real: la eficiencia de cada bloque y la utilidad de C1 a C3.

    Args:
        calibracion: la calibración.
        metas: las cifras a alcanzar.
        saldos: los saldos del banco.

    Returns:
        Los supuestos.
    """

    def eficiencia(periodo: str) -> Decimal:
        return calibracion.serie("PN07764EM", periodo)

    return Supuestos(
        saldo=saldos.total,
        provisiones=saldos.provisiones,
        castigos=saldos.castigos,
        rendimiento=parametro_por_producto(calibracion, "rendimiento"),
        fondeo=float(calibracion.serie("PN07816NM", "2026-09")),
        servicios=parametro_por_producto(calibracion, "servicios_sobre_margen"),
        gasto=(
            (ENE_SET_2025, eficiencia("2025-09"), ENE_SET_2025),
            (OCT_DIC_2025, eficiencia("2025-12"), ANIO_2025),
            (ENE_SET_2026, eficiencia("2026-09"), ENE_SET_2026),
        ),
        utilidad=(
            (ENE_SET_2025, metas.utilidad_ene_set_2025),
            (OCT_DIC_2025, metas.utilidad_2025 - metas.utilidad_ene_set_2025),
            (ENE_SET_2026, metas.utilidad_ene_set_2026),
        ),
    )


def construir_real(
    calibracion: Calibracion,
    supuestos: Supuestos,
    cartera: Cartera,
    red: Red,
    monto_desembolsos: np.ndarray,
) -> np.ndarray:
    """Arma el cubo del real.

    Args:
        calibracion: la calibración.
        supuestos: de ``armar_supuestos_reales``.
        cartera: la cartera.
        red: la red.
        monto_desembolsos: monto desembolsado por mes, agencia y producto.

    Returns:
        El cubo AC.
    """
    cubo = crear_cubo()
    lineas = calcular_lineas(calibracion, supuestos)
    escribir_lineas(cubo, MESES_REALES, lineas, armar_pesos_reales(calibracion, cartera, red))
    reales = list(MESES_REALES)
    productos = slice(0, CANTIDAD_PRODUCTOS)
    cubo[reales, :, productos, RANURA["meta_desembolsos"]] = monto_desembolsos[reales]
    cubo[reales, :, productos, RANURA["meta_saldo_colocaciones"]] = cartera.saldo_agencia[reales]
    cubo[reales, :, productos, RANURA["meta_saldo_atrasada"]] = cartera.atrasada_agencia[reales]
    return cubo
