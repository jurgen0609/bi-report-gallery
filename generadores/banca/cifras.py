"""Calcula las cifras de control C1 a C12 desde las filas que se escriben, y los rangos.

Entradas  : las tablas finales del sector y, para los rangos, la calibración.
Salidas   : cada cifra por su código, en millones de soles o en puntos porcentuales, y los rangos
            calibrados que el gold tiene que respetar.
"""

from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import numpy as np
import pyarrow as pa

from generadores.banca.calibracion import UNIDADES_POR_MILLON, Calibracion
from generadores.banca.cartera import ESTADOS
from generadores.banca.dimensiones import ID_AC, ID_FC, ID_PL, ID_RUBRO
from generadores.comun.salida import leer_unidades

ENE_SET_2025 = (20250101, 20250901)
ANIO_2025 = (20250101, 20251201)
ENE_SET_2026 = (20260101, 20260901)
CORTE = (20260901, 20260901)
ANIO_2026 = (20260101, 20261201)
ULTIMO_DIA_CORTE = 20260930
GASTOS = ("gastos_personal", "gastos_generales", "depreciacion")
MARGEN = ("ingresos_financieros", "gastos_financieros")
RESULTADO = (
    *MARGEN,
    "provisiones",
    "ingresos_servicios",
    *GASTOS,
    "otros_ingresos_gastos",
    "impuesto_renta",
)


class Hecho:
    """Columnas de un hecho como arreglos de NumPy, con filtros por fecha y rubro."""

    def __init__(self, tabla: pa.Table, monto: str) -> None:
        """Guarda las columnas.

        Args:
            tabla: el hecho.
            monto: columna decimal que se suma.
        """
        self.unidades = leer_unidades(tabla[monto])
        self.columnas = {
            nombre: tabla[nombre].to_numpy()
            for nombre in ("IdFecha", "IdProducto", "IdRubro", "IdEscenario")
            if nombre in tabla.column_names
        }

    def sumar(
        self,
        periodo: tuple[int, int],
        rubros: Sequence[str] = (),
        escenario: int | None = None,
        producto: int | None = None,
    ) -> int:
        """Suma las filas que cumplen los filtros.

        Args:
            periodo: primera y última clave de fecha, incluidas.
            rubros: códigos de rubro; vacío para no filtrar.
            escenario: clave del escenario.
            producto: clave del producto.

        Returns:
            La suma en unidades de 100 soles.
        """
        fecha = self.columnas["IdFecha"]
        mascara = (fecha >= periodo[0]) & (fecha <= periodo[1])
        if rubros:
            claves = [ID_RUBRO[codigo] for codigo in rubros]
            mascara &= np.isin(self.columnas["IdRubro"], claves)
        if escenario is not None:
            mascara &= self.columnas["IdEscenario"] == escenario
        if producto is not None:
            mascara &= self.columnas["IdProducto"] == producto
        return int(self.unidades[mascara].sum())


def millones(unidades: int | Fraction, decimales: int = 2) -> Decimal:
    """Expresa un monto en millones de soles.

    Args:
        unidades: monto en unidades de 100 soles.
        decimales: decimales del resultado.

    Returns:
        El monto redondeado con la mitad hacia arriba.
    """
    return redondear_fraccion(Fraction(unidades) / UNIDADES_POR_MILLON, decimales)


def redondear_fraccion(valor: Fraction, decimales: int = 2) -> Decimal:
    """Convierte una fracción exacta en decimal.

    Args:
        valor: la fracción.
        decimales: decimales del resultado.

    Returns:
        El número redondeado con la mitad hacia arriba.
    """
    exacto = Decimal(valor.numerator) / Decimal(valor.denominator)
    return exacto.quantize(Decimal(1).scaleb(-decimales), ROUND_HALF_UP)


def prorratear_plan(plan: Hecho, calendario: pa.Table) -> Fraction:
    """Suma la utilidad del plan de enero a setiembre de 2026 prorrateada por día hábil.

    Args:
        plan: hecho del plan.
        calendario: dimensión de fechas, con ``EsDiaHabil``.

    Returns:
        La suma exacta de los montos diarios.
    """
    dias = [
        clave
        for clave, habil in zip(
            calendario["IdFecha"].to_pylist(), calendario["EsDiaHabil"].to_pylist(), strict=True
        )
        if habil and ENE_SET_2026[0] <= clave <= ULTIMO_DIA_CORTE
    ]
    total = Fraction(0)
    for mes in sorted({clave // 100 for clave in dias}):
        del_mes = sum(clave // 100 == mes for clave in dias)
        primero = mes * 100 + 1
        monto = plan.sumar((primero, primero), RESULTADO, ID_PL)
        total += sum(Fraction(monto, del_mes) for _ in range(del_mes))
    return total


def calcular_puente(real: Hecho, plan: Hecho, cartera: Hecho) -> dict[str, Decimal]:
    """Descompone la utilidad real menos la planeada de enero a setiembre en seis palancas.

    Args:
        real: hecho del resultado.
        plan: hecho del plan.
        cartera: hecho de la cartera.

    Returns:
        Las palancas volumen, mix, tasa, riesgo, gastos y otros, y la brecha, en millones.
    """
    productos = range(1, 5)
    cantidad_meses = len(range(ENE_SET_2026[0], ENE_SET_2026[1] + 1, 100))
    meses = [ENE_SET_2026[0] + 100 * posicion for posicion in range(cantidad_meses)]
    saldo_ac = {
        p: Fraction(sum(cartera.sumar((m, m), producto=p) for m in meses), cantidad_meses)
        for p in productos
    }
    meta = ("meta_saldo_colocaciones",)
    saldo_pl = {
        p: Fraction(sum(plan.sumar((m, m), meta, ID_PL, p) for m in meses), cantidad_meses)
        for p in productos
    }
    margen_ac = {p: real.sumar(ENE_SET_2026, MARGEN, producto=p) for p in productos}
    margen_pl = {p: plan.sumar(ENE_SET_2026, MARGEN, ID_PL, p) for p in productos}
    unitario_ac = {p: margen_ac[p] / saldo_ac[p] for p in productos}
    unitario_pl = {p: margen_pl[p] / saldo_pl[p] for p in productos}
    total_ac, total_pl = sum(saldo_ac.values()), sum(saldo_pl.values())
    unitario_total = sum(margen_pl.values()) / total_pl

    def brecha(rubros: Sequence[str]) -> int:
        return real.sumar(ENE_SET_2026, rubros) - plan.sumar(ENE_SET_2026, rubros, ID_PL)

    palancas = {
        "volumen": (total_ac - total_pl) * unitario_total,
        "mix": sum(
            (saldo_ac[p] - total_ac * saldo_pl[p] / total_pl) * unitario_pl[p] for p in productos
        ),
        "tasa": sum(saldo_ac[p] * (unitario_ac[p] - unitario_pl[p]) for p in productos),
        "riesgo": brecha(("provisiones",)),
        "gastos": brecha(GASTOS),
        "otros": brecha(("ingresos_servicios", "otros_ingresos_gastos", "impuesto_renta")),
        "brecha_utilidad": brecha(RESULTADO),
    }
    return {f"c10_{nombre}": millones(valor) for nombre, valor in palancas.items()}


def calcular_cifras(tablas: Mapping[str, pa.Table]) -> dict[str, Decimal | int]:
    """Calcula C1 a C12 desde las tablas finales, sin usar las metas del generador.

    Args:
        tablas: las tablas del sector por nombre.

    Returns:
        Cada cifra por su código.
    """
    real = Hecho(tablas["resultado"], "Monto")
    plan = Hecho(tablas["plan"], "Monto")
    cartera = Hecho(tablas["cartera"], "Saldo")
    estado = np.array(tablas["cartera"]["Estado"].to_pylist())
    atrasado = np.isin(estado, ESTADOS[2:]) & (cartera.columnas["IdFecha"] == CORTE[0])
    desembolso = Hecho(tablas["desembolso"], "Monto")
    patrimonio = tablas["patrimonio"]
    cierre = leer_unidades(patrimonio["PatrimonioCierre"])
    en_corte = (patrimonio["IdFecha"].to_numpy() == CORTE[0]) & (
        patrimonio["IdEscenario"].to_numpy() == ID_AC
    )

    def eficiencia(hecho: Hecho, escenario: int | None) -> Decimal:
        gasto = -hecho.sumar(ENE_SET_2026, GASTOS, escenario)
        base = hecho.sumar(ENE_SET_2026, (*MARGEN, "ingresos_servicios"), escenario)
        return redondear_fraccion(Fraction(gasto * 100, base))

    colocaciones_pl = plan.sumar(CORTE, ("meta_saldo_colocaciones",), ID_PL)
    atrasada_pl = plan.sumar(CORTE, ("meta_saldo_atrasada",), ID_PL)
    en_nueve_meses = (desembolso.columnas["IdFecha"] >= ENE_SET_2026[0]) & (
        desembolso.columnas["IdFecha"] <= ULTIMO_DIA_CORTE
    )
    return {
        "c01_utilidad_ac_ene_set_2026": millones(real.sumar(ENE_SET_2026)),
        "c02_utilidad_ac_ene_set_2025": millones(real.sumar(ENE_SET_2025)),
        "c03_utilidad_ac_2025": millones(real.sumar(ANIO_2025)),
        "c04_colocaciones_set_2026": millones(cartera.sumar(CORTE)),
        "c05_cartera_atrasada_set_2026": millones(int(cartera.unidades[atrasado].sum())),
        "c06_eficiencia_ac_pct": eficiencia(real, None),
        "c07_utilidad_pl_ene_set_2026": millones(plan.sumar(ENE_SET_2026, RESULTADO, ID_PL)),
        "c07_colocaciones_pl_set_2026": millones(colocaciones_pl),
        "c07_morosidad_pl_pct": redondear_fraccion(Fraction(atrasada_pl * 100, colocaciones_pl)),
        "c07_eficiencia_pl_pct": eficiencia(plan, ID_PL),
        "c07_utilidad_pl_2026": millones(plan.sumar(ANIO_2026, RESULTADO, ID_PL)),
        "c07_utilidad_pl_2025": millones(plan.sumar(ANIO_2025, RESULTADO, ID_PL)),
        "c08_patrimonio_ac_set_2026": millones(int(cierre[en_corte].sum())),
        "c09_plan_prorrateado_ene_set_2026": millones(prorratear_plan(plan, tablas["calendario"])),
        **calcular_puente(real, plan, cartera),
        "c11_desembolsos_filas_ene_set_2026": int(en_nueve_meses.sum()),
        "c11_desembolsos_monto_ene_set_2026": millones(
            int(desembolso.unidades[en_nueve_meses].sum()), 4
        ),
        "c12_utilidad_fc_ene_set_2026": millones(plan.sumar(ENE_SET_2026, RESULTADO, ID_FC)),
    }


def calcular_rangos(calibracion: Calibracion) -> dict[str, object]:
    """Junta los rangos de las series con los que el gold se compara.

    Args:
        calibracion: la calibración.

    Returns:
        Mínimo y máximo de la tasa de cada producto, del crecimiento mensual del saldo, de la
        cobertura y del ROE anual, como texto.
    """
    banda = Decimal(str(calibracion.datos["desembolso"]["banda_hipotecario"]))
    tasas = []
    for clave, producto in enumerate(calibracion.productos, start=1):
        valores = [calibracion.serie(codigo, "2026-09") for codigo in producto["series_tasa"]]
        minimo, maximo = min(valores), max(valores)
        if len(valores) == 1:
            minimo, maximo = minimo - banda, maximo + banda
        tasas.append({"IdProducto": clave, "minimo": str(minimo), "maximo": str(maximo)})

    def extremos(codigo: str) -> dict[str, str]:
        valores = [Decimal(v) for v in calibracion.datos["serie"][codigo]["valores"].values()]
        return {"minimo": str(min(valores)), "maximo": str(max(valores))}

    return {
        "tasa_producto": tasas,
        "crecimiento_mensual": extremos("PN07728EM"),
        "cobertura": extremos("PM06276MA"),
        "roe_anual": extremos("PM06279MA"),
    }
