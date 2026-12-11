"""Calcula las cifras de control C10 a C14 de Comercial desde las filas del embudo.

Entradas  : la tabla solicitud, la dimensión de fechas y los nombres de los productos.
Salidas   : cada cifra por su código; montos en millones de soles y tasas en puntos porcentuales.
"""

from collections.abc import Mapping, Sequence
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc

from generadores.banca.cifras import millones, redondear_fraccion
from generadores.banca.solicitudes import (
    DESEMBOLSADA,
    DESISTIDA,
    EN_EVALUACION,
    ESTADOS,
    POR_DESEMBOLSAR,
    RECHAZADA,
    SIN_DESEMBOLSO,
    SIN_FECHA,
)
from generadores.comun.salida import leer_unidades

# C13 mide cohortes maduras: 2025 y de enero a agosto de 2026.
PERIODOS = {"2025": (20250101, 20251231), "2026": (20260101, 20260831)}
FIN_COHORTE_PREVIA = 20241231
CORTE = 20260930
NOMBRES_ESTADO = (
    "desembolsadas",
    "aprobadas_sin_desembolso",
    "aprobadas_por_desembolsar",
    "rechazadas",
    "desistidas",
    "en_evaluacion",
)


def leer_solicitudes(solicitud: pa.Table) -> dict[str, np.ndarray]:
    """Deja las columnas del embudo como arreglos de enteros.

    Args:
        solicitud: la tabla solicitud.

    Returns:
        Las columnas; una fecha o una respuesta vacía vale ``SIN_FECHA``.
    """
    columnas = {
        nombre: pc.fill_null(solicitud[nombre], SIN_FECHA).to_numpy()
        for nombre in (
            "IdProducto",
            "IdFechaIngreso",
            "IdFechaDecision",
            "IdFechaDesembolso",
            "DiasRespuesta",
        )
    }
    columnas["Estado"] = pc.index_in(solicitud["Estado"], pa.array(ESTADOS)).to_numpy()
    columnas["Monto"] = leer_unidades(solicitud["MontoSolicitado"])
    return columnas


def contar(mascara: np.ndarray) -> int:
    """Cuenta las filas marcadas.

    Args:
        mascara: una marca por fila.

    Returns:
        La cantidad.
    """
    return int(np.count_nonzero(mascara))


def porcentaje(parte: int, total: int) -> Decimal:
    """Expresa una razón de conteos en puntos porcentuales.

    Args:
        parte: numerador.
        total: denominador.

    Returns:
        El porcentaje con 2 decimales.
    """
    return redondear_fraccion(Fraction(parte * 100, total))


def calcular_tasas(
    filas: Mapping[str, np.ndarray], mascara: np.ndarray, estandar: int
) -> dict[str, Decimal]:
    """Calcula las cuatro tasas del embudo de un grupo de solicitudes.

    Args:
        filas: las columnas del embudo.
        mascara: las solicitudes del grupo.
        estandar: días hábiles de respuesta del producto.

    Returns:
        Aprobación, desistimiento, conversión y porcentaje dentro del estándar.
    """
    estado = filas["Estado"][mascara]
    dias = filas["DiasRespuesta"][mascara]
    aprobadas = contar(np.isin(estado, (DESEMBOLSADA, SIN_DESEMBOLSO, POR_DESEMBOLSAR)))
    desembolsadas = contar(estado == DESEMBOLSADA)
    decididas = contar(dias != SIN_FECHA)
    return {
        "aprobacion": porcentaje(aprobadas, aprobadas + contar(estado == RECHAZADA)),
        "desistimiento": porcentaje(contar(estado == DESISTIDA), len(estado)),
        "conversion": porcentaje(desembolsadas, desembolsadas + contar(estado == SIN_DESEMBOLSO)),
        "en_estandar": porcentaje(contar((dias != SIN_FECHA) & (dias <= estandar)), decididas),
    }


def contar_fechas_invalidas(filas: Mapping[str, np.ndarray], calendario: pa.Table) -> int:
    """Cuenta las solicitudes con fechas fuera de orden, de calendario o del corte.

    Args:
        filas: las columnas del embudo.
        calendario: dimensión de fechas, con ``EsDiaHabil``.

    Returns:
        La cantidad de solicitudes que incumplen C14.
    """
    habiles = np.array(
        calendario["IdFecha"].filter(calendario["EsDiaHabil"]).to_numpy(), dtype=np.int64
    )
    ingreso = filas["IdFechaIngreso"]
    invalidas = (ingreso < habiles[0]) | (ingreso > CORTE) | ~np.isin(ingreso, habiles)
    previa = ingreso
    for nombre in ("IdFechaDecision", "IdFechaDesembolso"):
        fecha = filas[nombre]
        presente = fecha != SIN_FECHA
        invalidas |= presente & ((fecha < previa) | (fecha > CORTE) | ~np.isin(fecha, habiles))
        previa = np.where(presente, fecha, previa)
    return contar(invalidas)


def calcular_cifras_embudo(
    solicitud: pa.Table,
    calendario: pa.Table,
    productos: Sequence[Mapping],
) -> dict[str, Decimal | int]:
    """Calcula C10 a C14 desde la tabla final de solicitudes.

    Args:
        solicitud: la tabla solicitud.
        calendario: la dimensión de fechas.
        productos: supuestos del embudo de cada producto, en el orden de su clave.

    Returns:
        Cada cifra por su código.
    """
    filas = leer_solicitudes(solicitud)
    estado = filas["Estado"]
    ingreso = filas["IdFechaIngreso"]
    dias = filas["DiasRespuesta"]
    desembolsada = estado == DESEMBOLSADA
    estandar = np.array([p["estandar"] for p in productos])[filas["IdProducto"] - 1]
    cifras: dict[str, Decimal | int] = {
        "c10_desembolsadas_filas": contar(desembolsada),
        "c10_desembolsadas_monto": millones(int(filas["Monto"][desembolsada].sum()), 4),
        "c11_ingresadas": len(estado),
        "c11_ingresadas_diciembre_2024": contar(ingreso <= FIN_COHORTE_PREVIA),
        "c11_decididas": contar(dias != SIN_FECHA),
        "c12_monto_solicitado": millones(int(filas["Monto"].sum()), 4),
        "c12_dias_respuesta": int(dias[dias != SIN_FECHA].sum()),
        "c12_decididas_en_estandar": contar((dias != SIN_FECHA) & (dias <= estandar)),
        "c14_fechas_invalidas": contar_fechas_invalidas(filas, calendario),
    }
    for codigo in range(EN_EVALUACION + 1):
        cifras[f"c11_{NOMBRES_ESTADO[codigo]}"] = contar(estado == codigo)
    for posicion, producto in enumerate(productos, start=1):
        for periodo, (desde, hasta) in PERIODOS.items():
            mascara = (filas["IdProducto"] == posicion) & (ingreso >= desde) & (ingreso <= hasta)
            for tasa, valor in calcular_tasas(filas, mascara, producto["estandar"]).items():
                cifras[f"c13_{producto['nombre'].lower()}_{periodo}_{tasa}_pct"] = valor
    return cifras
