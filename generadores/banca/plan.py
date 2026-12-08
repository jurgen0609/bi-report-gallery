"""Construye el plan aprobado, el forecast de cierre y el patrimonio.

Entradas  : la calibración, las metas del patrimonio, los saldos y el cubo del real.
Salidas   : el cubo PL de 2025 y 2026, el cubo FC de 2026 y la tabla patrimonio; una fila por mes
            y escenario.
"""

from decimal import Decimal

import numpy as np
import pyarrow as pa

from generadores.banca.calibracion import (
    ANIO_2025,
    ENE_SET_2025,
    ENE_SET_2026,
    MES_CIERRE_2025,
    MES_CORTE,
    MESES,
    OCT_DIC_2025,
    OCT_DIC_2026,
    Calibracion,
    Metas,
    a_unidades,
)
from generadores.banca.cartera import Saldos, parametro_por_producto
from generadores.banca.cubo import (
    CANTIDAD_PRODUCTOS,
    RANURA,
    RANURAS_SALDO,
    calcular_id_mes,
    calcular_utilidad_mensual,
    crear_cubo,
)
from generadores.banca.dimensiones import ID_AC, ID_FC, ID_PL
from generadores.banca.estado_resultados import (
    LINEAS_GASTO,
    Pesos,
    Supuestos,
    calcular_lineas,
    escribir_lineas,
)
from generadores.comun.azar import repartir_a_la_mayor
from generadores.comun.salida import armar_decimal

MESES_PLAN = range(1, len(MESES))
MESES_FORECAST = range(MES_CIERRE_2025 + 1, len(MESES))
MESES_POR_ANIO = 12


def mes_de_referencia(mes: int) -> int:
    """Devuelve el mes del real cuya forma toma el plan.

    El plan de un año se reparte como el real del año anterior; el de 2025, sin real previo,
    como el real de 2025.

    Args:
        mes: posición en el eje.

    Returns:
        La posición del mes de referencia.
    """
    return mes if mes <= MES_CIERRE_2025 else mes - MESES_POR_ANIO


def construir_supuestos_plan(
    calibracion: Calibracion, saldos: Saldos
) -> tuple[Supuestos, np.ndarray]:
    """Fija los saldos y parámetros planeados de 2025 y 2026.

    Args:
        calibracion: la calibración.
        saldos: los saldos reales, de donde sale el saldo de apertura.

    Returns:
        Los supuestos del plan y la cartera atrasada planeada por mes y producto.
    """
    plan = calibracion.datos["plan"]
    total = np.zeros(len(MESES))
    total[0] = saldos.total[0].sum()
    crecimiento_2025 = 1 + float(plan["crecimiento_mensual_2025"]) / 100
    for mes in ANIO_2025:
        total[mes] = total[mes - 1] * crecimiento_2025
    meta_corte = a_unidades(plan["colocaciones_set_2026"])
    meses_hasta_corte = MES_CORTE - MES_CIERRE_2025
    ritmo = (meta_corte / total[MES_CIERRE_2025]) ** (1 / meses_hasta_corte)
    for mes in range(MES_CIERRE_2025 + 1, len(MESES)):
        total[mes] = total[mes - 1] * ritmo
    total = np.rint(total).astype(np.int64)
    total[MES_CORTE] = meta_corte

    morosidad = np.full(len(MESES), float(plan["morosidad_set_2026"]))
    morosidad[ANIO_2025] = np.linspace(
        float(plan["morosidad_inicio_2025"]), float(plan["morosidad_fin_2025"]), len(ANIO_2025)
    )
    morosidad[ENE_SET_2026] = np.linspace(
        float(plan["morosidad_inicio_2026"]),
        float(plan["morosidad_set_2026"]),
        len(ENE_SET_2026),
    )
    cobertura = np.full(len(MESES), plan["cobertura_set_2026"])
    cobertura[: MES_CORTE + 1] = np.linspace(
        calibracion.datos["cartera"]["cobertura_inicial"],
        plan["cobertura_set_2026"],
        MES_CORTE + 1,
    )
    mix = parametro_por_producto(calibracion, "mix_plan")
    relativa = parametro_por_producto(calibracion, "morosidad_relativa")
    forma = (len(MESES), CANTIDAD_PRODUCTOS)
    saldo, atrasada, provisiones, castigos = (np.zeros(forma, dtype=np.int64) for _ in range(4))
    saldo[0], atrasada[0] = saldos.total[0], saldos.atrasada[0]
    provisiones[0] = saldos.provisiones[0]
    for mes in MESES_PLAN:
        saldo[mes] = repartir_a_la_mayor(int(total[mes]), mix)
        atrasada_total = round(total[mes] * morosidad[mes] / 100)
        atrasada[mes] = repartir_a_la_mayor(atrasada_total, saldo[mes] * relativa)
        provisiones[mes] = repartir_a_la_mayor(
            round(atrasada_total * cobertura[mes]), atrasada[mes].astype(float)
        )
        castigo = plan["castigo_2025" if mes <= MES_CIERRE_2025 else "castigo_2026"]
        castigos[mes] = np.rint(atrasada[mes - 1] * castigo)
    eficiencia_2025 = plan["eficiencia_2025"]
    eficiencia_2026 = plan["eficiencia_2026"]
    utilidad_ene_set = a_unidades(plan["utilidad_9m_2026"])
    return Supuestos(
        saldo=saldo,
        provisiones=provisiones,
        castigos=castigos,
        rendimiento=parametro_por_producto(calibracion, "rendimiento_plan"),
        fondeo=plan["tasa_fondeo"],
        servicios=parametro_por_producto(calibracion, "servicios_plan"),
        gasto=(
            (ENE_SET_2025, Decimal(eficiencia_2025), ENE_SET_2025),
            (OCT_DIC_2025, Decimal(eficiencia_2025), ANIO_2025),
            (ENE_SET_2026, Decimal(eficiencia_2026), ENE_SET_2026),
            (OCT_DIC_2026, Decimal(eficiencia_2026), OCT_DIC_2026),
        ),
        utilidad=(
            (ANIO_2025, a_unidades(plan["utilidad_2025"])),
            (ENE_SET_2026, utilidad_ene_set),
            (OCT_DIC_2026, a_unidades(plan["utilidad_2026"]) - utilidad_ene_set),
        ),
    ), atrasada


def construir_plan(calibracion: Calibracion, saldos: Saldos, real: np.ndarray) -> np.ndarray:
    """Arma el cubo del plan: totales de C7, repartidos como el real del año anterior.

    Args:
        calibracion: la calibración.
        saldos: los saldos reales.
        real: el cubo AC.

    Returns:
        El cubo PL.
    """
    supuestos, atrasada = construir_supuestos_plan(calibracion, saldos)
    cubo = crear_cubo()
    escribir_lineas(
        cubo, MESES_PLAN, calcular_lineas(calibracion, supuestos), armar_pesos_plan(real)
    )
    crecimiento = 1 + calibracion.datos["plan"]["crecimiento_desembolsos"]
    metas = (("meta_saldo_colocaciones", supuestos.saldo), ("meta_saldo_atrasada", atrasada))
    for mes in MESES_PLAN:
        referencia = mes_de_referencia(mes)
        desembolsos = real[referencia, :, :, RANURA["meta_desembolsos"]]
        cubo[mes, :, :, RANURA["meta_desembolsos"]] = np.rint(desembolsos * crecimiento)
        for codigo, totales in metas:
            forma = real[referencia, :, :, RANURA[codigo]]
            for producto in range(CANTIDAD_PRODUCTOS):
                cubo[mes, :, producto, RANURA[codigo]] = repartir_a_la_mayor(
                    int(totales[mes, producto]), forma[:, producto].astype(float)
                )
    return cubo


def armar_pesos_plan(real: np.ndarray) -> Pesos:
    """Define el reparto del plan: la forma del real del mes de referencia.

    Args:
        real: el cubo AC.

    Returns:
        La función de pesos de ``escribir_lineas``.
    """

    def pesos(codigo: str, mes: int) -> np.ndarray:
        forma = np.abs(real[mes_de_referencia(mes), :, :, RANURA[codigo]]).astype(float)
        return forma if codigo in LINEAS_GASTO else forma[:, :CANTIDAD_PRODUCTOS]

    return pesos


def construir_forecast(real: np.ndarray, plan: np.ndarray) -> np.ndarray:
    """Arma el forecast: el real hasta el corte y, después, el plan escalado por su avance.

    Cada rubro de octubre a diciembre es su plan por la razón entre real y plan de enero a
    setiembre; en un saldo, la razón es la del corte.

    Args:
        real: el cubo AC.
        plan: el cubo PL.

    Returns:
        El cubo FC, solo con los meses de 2026.
    """
    cubo = crear_cubo()
    cubo[list(ENE_SET_2026)] = real[list(ENE_SET_2026)]
    for ranura in range(cubo.shape[-1]):
        meses = [MES_CORTE] if ranura in RANURAS_SALDO else list(ENE_SET_2026)
        razon = real[meses, :, :, ranura].sum() / plan[meses, :, :, ranura].sum()
        pendientes = list(OCT_DIC_2026)
        cubo[pendientes, :, :, ranura] = np.rint(plan[pendientes, :, :, ranura] * razon)
    return cubo


def construir_patrimonio(
    metas: Metas, real: np.ndarray, plan: np.ndarray, forecast: np.ndarray, mes_dividendo: int
) -> pa.Table:
    """Arma el patrimonio de cierre de cada mes y escenario: utilidad menos dividendos.

    El plan de 2026 y el forecast parten del patrimonio real del cierre anterior.

    Args:
        metas: apertura y dividendos.
        real: el cubo AC.
        plan: el cubo PL.
        forecast: el cubo FC.
        mes_dividendo: mes del año en que se paga el dividendo.

    Returns:
        La tabla.
    """
    dividendos = np.zeros(len(MESES), dtype=np.int64)
    dividendos[mes_dividendo] = metas.dividendo_2025
    dividendos[mes_dividendo + MESES_POR_ANIO] = metas.dividendo_2026
    utilidad_real = calcular_utilidad_mensual(real)
    cierre_real = metas.patrimonio_apertura + np.cumsum(utilidad_real - dividendos)

    filas = [(0, ID_AC, metas.patrimonio_apertura)]
    filas += [(mes, ID_AC, cierre_real[mes]) for mes in range(1, MES_CORTE + 1)]
    series = (
        (ID_PL, calcular_utilidad_mensual(plan), ANIO_2025, 0),
        (ID_PL, calcular_utilidad_mensual(plan), MESES_FORECAST, MES_CIERRE_2025),
        (ID_FC, calcular_utilidad_mensual(forecast), MESES_FORECAST, MES_CIERRE_2025),
    )
    for escenario, utilidad, meses, desde in series:
        cierre = cierre_real[desde]
        for mes in meses:
            cierre += utilidad[mes] - dividendos[mes]
            filas.append((mes, escenario, cierre))
    mes, escenario, cierre = (np.array(columna) for columna in zip(*filas, strict=True))
    return pa.table(
        {
            "IdFecha": pa.array([calcular_id_mes(m) for m in mes], pa.int32()),
            "IdEscenario": pa.array(escenario, pa.int8()),
            "PatrimonioCierre": armar_decimal(cierre, 18, 4),
            "Dividendo": armar_decimal(dividendos[mes], 18, 4),
        }
    )
