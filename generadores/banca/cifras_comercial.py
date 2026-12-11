"""Calcula las cifras de control C1 a C8 de Comercial desde las filas que se escriben.

Entradas  : las tablas calendario, agencia, producto, desembolso, plan y cartera del sector.
Salidas   : cada cifra por su código; montos en millones de soles y avances en puntos porcentuales,
            con los decimales que firma la spec de Comercial.
"""

from collections.abc import Collection, Mapping
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pyarrow as pa

from generadores.banca.cifras import millones, redondear_fraccion
from generadores.banca.dimensiones import ID_PL, ID_RUBRO
from generadores.comun.salida import leer_unidades

CORTE = 20260930
MES_CORTE = 202609
MES_SIGUIENTE = 202610
SEMANA_CERRADA = (2026, 39)
SEMANA_EN_CURSO = (2026, 40)
SEMANAS_TENDENCIA = range(28, 41)
DECIMALES_SEMANA = 1
DECIMALES_PARTE = 2


def nombrar(texto: str) -> str:
    """Deja un nombre de zona o de producto como parte del código de una cifra.

    Args:
        texto: el nombre, como lo trae su dimensión.

    Returns:
        En minúsculas y con guion bajo en lugar de espacio.
    """
    return texto.lower().replace(" ", "_")


class Comercial:
    """Desembolsos, meta de desembolsos y calendario ISO, con sumas por días y agencias."""

    def __init__(self, tablas: Mapping[str, pa.Table]) -> None:
        """Guarda las columnas que usan las cifras.

        Args:
            tablas: las tablas del sector por nombre.
        """
        calendario = tablas["calendario"]
        self.claves = calendario["IdFecha"].to_numpy()
        self.habil = calendario["EsDiaHabil"].to_numpy(zero_copy_only=False)
        iso = [fecha.isocalendar() for fecha in calendario["Fecha"].to_pylist()]
        self.semana = np.array([(dia.year, dia.week) for dia in iso])
        meses, habiles = np.unique(self.claves[self.habil] // 100, return_counts=True)
        self.habiles_mes = dict(zip(meses.tolist(), habiles.tolist(), strict=True))
        desembolso = tablas["desembolso"]
        self.real = {
            "IdFecha": desembolso["IdFecha"].to_numpy(),
            "IdAgencia": desembolso["IdAgencia"].to_numpy(),
            "IdProducto": desembolso["IdProducto"].to_numpy(),
            "Unidades": leer_unidades(desembolso["Monto"]),
        }
        plan = tablas["plan"]
        es_meta = (plan["IdRubro"].to_numpy() == ID_RUBRO["meta_desembolsos"]) & (
            plan["IdEscenario"].to_numpy() == ID_PL
        )
        self.meta = {
            "Mes": plan["IdFecha"].to_numpy()[es_meta] // 100,
            "IdAgencia": plan["IdAgencia"].to_numpy()[es_meta],
            "IdProducto": plan["IdProducto"].to_numpy()[es_meta],
            "Unidades": leer_unidades(plan["Monto"])[es_meta],
        }

    def dias(self, semana: tuple[int, int], hasta: int | None = CORTE) -> set:
        """Lista los días de una semana ISO.

        Args:
            semana: año ISO y número de semana.
            hasta: última clave de fecha que entra; ninguna para la semana completa.

        Returns:
            Las claves de fecha.
        """
        mascara = np.all(self.semana == semana, axis=1)
        if hasta is not None:
            mascara &= self.claves <= hasta
        return set(self.claves[mascara].tolist())

    def dias_del_mes(self, mes: int) -> set:
        """Lista los días de un mes.

        Args:
            mes: el mes, ``AAAAMM``.

        Returns:
            Las claves de fecha.
        """
        return set(self.claves[self.claves // 100 == mes].tolist())

    def sumar_real(
        self,
        dias: Collection[int],
        agencias: Collection[int] | None = None,
        producto: int | None = None,
    ) -> tuple[int, int]:
        """Suma los desembolsos de los días y del ámbito pedidos.

        Args:
            dias: claves de fecha.
            agencias: claves de agencia; ninguna para toda la red.
            producto: clave del producto.

        Returns:
            El monto en unidades de 100 soles y las operaciones.
        """
        mascara = np.isin(self.real["IdFecha"], list(dias))
        if agencias is not None:
            mascara &= np.isin(self.real["IdAgencia"], list(agencias))
        if producto is not None:
            mascara &= self.real["IdProducto"] == producto
        return int(self.real["Unidades"][mascara].sum()), int(np.count_nonzero(mascara))

    def prorratear_meta(
        self,
        dias: Collection[int],
        agencias: Collection[int] | None = None,
        producto: int | None = None,
    ) -> Fraction:
        """Suma la meta de desembolsos de los días pedidos, repartida por día hábil de su mes.

        Args:
            dias: claves de fecha; los días no hábiles no llevan meta.
            agencias: claves de agencia; ninguna para toda la red.
            producto: clave del producto.

        Returns:
            La meta exacta en unidades de 100 soles.
        """
        mascara = np.ones(len(self.meta["Mes"]), dtype=bool)
        if agencias is not None:
            mascara &= np.isin(self.meta["IdAgencia"], list(agencias))
        if producto is not None:
            mascara &= self.meta["IdProducto"] == producto
        habiles = self.claves[self.habil & np.isin(self.claves, list(dias))]
        meses, cuenta = np.unique(habiles // 100, return_counts=True)
        total = Fraction(0)
        for mes, dias_mes in zip(meses.tolist(), cuenta.tolist(), strict=True):
            del_mes = int(self.meta["Unidades"][mascara & (self.meta["Mes"] == mes)].sum())
            total += Fraction(del_mes * dias_mes, self.habiles_mes[mes])
        return total

    def avance(
        self,
        dias: Collection[int],
        agencias: Collection[int] | None = None,
        producto: int | None = None,
    ) -> Decimal:
        """Calcula el avance de desembolsos contra la meta prorrateada.

        Args:
            dias: claves de fecha.
            agencias: claves de agencia; ninguna para toda la red.
            producto: clave del producto.

        Returns:
            El avance en puntos porcentuales, con 1 decimal.
        """
        real, _ = self.sumar_real(dias, agencias, producto)
        meta = self.prorratear_meta(dias, agencias, producto)
        return redondear_fraccion(real * 100 / meta, DECIMALES_SEMANA)


def calcular_semanas(comercial: Comercial) -> dict[str, Decimal | int]:
    """Calcula C1 a C3: la meta de la S40, la S39 cerrada y la S40 al corte.

    Args:
        comercial: los hechos de Comercial.

    Returns:
        Cada cifra por su código.
    """
    completa = comercial.dias(SEMANA_EN_CURSO, hasta=None)
    cerrada = comercial.dias(SEMANA_CERRADA)
    en_curso = comercial.dias(SEMANA_EN_CURSO)
    real_cerrada, operaciones_cerrada = comercial.sumar_real(cerrada)
    real_anterior, _ = comercial.sumar_real(comercial.dias((2025, SEMANA_CERRADA[1])))
    real_en_curso, operaciones_en_curso = comercial.sumar_real(en_curso)
    meta_completa = comercial.prorratear_meta(completa)
    return {
        "c01_meta_s40": millones(meta_completa, DECIMALES_SEMANA),
        "c01_meta_s40_setiembre": millones(
            comercial.prorratear_meta(completa & comercial.dias_del_mes(MES_CORTE)),
            DECIMALES_PARTE,
        ),
        "c01_meta_s40_octubre": millones(
            comercial.prorratear_meta(completa & comercial.dias_del_mes(MES_SIGUIENTE)),
            DECIMALES_PARTE,
        ),
        "c02_desembolsos_s39": millones(real_cerrada, DECIMALES_SEMANA),
        "c02_meta_s39": millones(comercial.prorratear_meta(cerrada), DECIMALES_SEMANA),
        "c02_avance_s39_pct": comercial.avance(cerrada),
        "c02_operaciones_s39": operaciones_cerrada,
        "c02_desembolsos_s39_2025": millones(real_anterior, DECIMALES_SEMANA),
        "c02_variacion_py_s39_pct": redondear_fraccion(
            Fraction(real_cerrada * 100, real_anterior) - 100, DECIMALES_SEMANA
        ),
        "c03_desembolsos_s40": millones(real_en_curso, DECIMALES_SEMANA),
        "c03_meta_a_la_fecha_s40": millones(comercial.prorratear_meta(en_curso), DECIMALES_SEMANA),
        "c03_avance_s40_pct": comercial.avance(en_curso),
        "c03_operaciones_s40": operaciones_en_curso,
    }


def calcular_mes(comercial: Comercial) -> dict[str, Decimal | int]:
    """Calcula C4: setiembre de 2026 cerrado.

    Args:
        comercial: los hechos de Comercial.

    Returns:
        Cada cifra por su código.
    """
    setiembre = comercial.dias_del_mes(MES_CORTE)
    real, operaciones = comercial.sumar_real(setiembre)
    return {
        "c04_desembolsos_set_2026": millones(real, DECIMALES_SEMANA),
        "c04_meta_set_2026": millones(comercial.prorratear_meta(setiembre), DECIMALES_SEMANA),
        "c04_avance_set_2026_pct": comercial.avance(setiembre),
        "c04_operaciones_set_2026": operaciones,
    }


def calcular_ambitos(
    comercial: Comercial, agencia: pa.Table, producto: pa.Table
) -> dict[str, Decimal]:
    """Calcula C5, C6 y C7: el avance de la S39 por zona y por producto, y trece semanas.

    Args:
        comercial: los hechos de Comercial.
        agencia: la dimensión de agencias, con ``Zona`` y ``EsSede``.
        producto: la dimensión de productos.

    Returns:
        Cada cifra por su código.
    """
    cerrada = comercial.dias(SEMANA_CERRADA)
    cifras = {}
    zonas: dict[str, list[int]] = {}
    for clave, zona, es_sede in zip(
        agencia["IdAgencia"].to_pylist(),
        agencia["Zona"].to_pylist(),
        agencia["EsSede"].to_pylist(),
        strict=True,
    ):
        if not es_sede:
            zonas.setdefault(zona, []).append(clave)
    for zona, agencias in zonas.items():
        cifras[f"c05_avance_s39_{nombrar(zona)}_pct"] = comercial.avance(cerrada, agencias)
    con_meta = set(comercial.meta["IdProducto"].tolist())
    for clave, nombre in zip(
        producto["IdProducto"].to_pylist(), producto["NombreProducto"].to_pylist(), strict=True
    ):
        # «Sin producto» no tiene plan: su avance no existe.
        if clave in con_meta:
            cifras[f"c06_avance_s39_{nombrar(nombre)}_pct"] = comercial.avance(
                cerrada, producto=clave
            )
    for numero in SEMANAS_TENDENCIA:
        semana = comercial.dias((SEMANA_CERRADA[0], numero))
        cifras[f"c07_avance_s{numero}_pct"] = comercial.avance(semana)
    return cifras


def calcular_colocaciones(cartera: pa.Table, plan: pa.Table) -> dict[str, Decimal]:
    """Calcula C8: las colocaciones a setiembre de 2026 contra su meta, total y por agencia.

    Args:
        cartera: el hecho de la cartera.
        plan: el hecho del plan.

    Returns:
        Cada cifra por su código.
    """
    primer_dia = MES_CORTE * 100 + 1
    en_corte = cartera["IdFecha"].to_numpy() == primer_dia
    saldo = leer_unidades(cartera["Saldo"])[en_corte]
    agencia_saldo = cartera["IdAgencia"].to_numpy()[en_corte]
    es_meta = (
        (plan["IdFecha"].to_numpy() == primer_dia)
        & (plan["IdRubro"].to_numpy() == ID_RUBRO["meta_saldo_colocaciones"])
        & (plan["IdEscenario"].to_numpy() == ID_PL)
    )
    meta = leer_unidades(plan["Monto"])[es_meta]
    agencia_meta = plan["IdAgencia"].to_numpy()[es_meta]
    avances = [
        Fraction(
            int(saldo[agencia_saldo == clave].sum()) * 100, int(meta[agencia_meta == clave].sum())
        )
        for clave in np.unique(agencia_meta).tolist()
    ]
    total_saldo, total_meta = int(saldo.sum()), int(meta.sum())
    return {
        "c08_colocaciones_set_2026": millones(total_saldo, DECIMALES_PARTE),
        "c08_meta_colocaciones_set_2026": millones(total_meta, DECIMALES_PARTE),
        "c08_avance_colocaciones_pct": redondear_fraccion(
            Fraction(total_saldo * 100, total_meta), DECIMALES_SEMANA
        ),
        "c08_avance_agencia_minimo_pct": redondear_fraccion(min(avances), DECIMALES_SEMANA),
        "c08_avance_agencia_maximo_pct": redondear_fraccion(max(avances), DECIMALES_SEMANA),
    }


def calcular_cifras_comercial(tablas: Mapping[str, pa.Table]) -> dict[str, Decimal | int]:
    """Calcula C1 a C8 de Comercial desde las tablas finales, sin usar las metas del generador.

    Args:
        tablas: las tablas del sector por nombre.

    Returns:
        Cada cifra por su código.
    """
    comercial = Comercial(tablas)
    return {
        **calcular_semanas(comercial),
        **calcular_mes(comercial),
        **calcular_ambitos(comercial, tablas["agencia"], tablas["producto"]),
        **calcular_colocaciones(tablas["cartera"], tablas["plan"]),
    }
