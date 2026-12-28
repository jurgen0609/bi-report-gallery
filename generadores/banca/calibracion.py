"""Lee la calibración del banco y deriva las metas que el generador alcanza por construcción.

Entradas  : ``generadores/banca/calibracion.toml``.
Salidas   : la calibración y las metas en unidades enteras de 100 soles (0,0001 millones), más el
            eje de meses que comparten los hechos.
"""

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

RUTA_CALIBRACION = Path(__file__).resolve().parent / "calibracion.toml"
# Una unidad son 100 soles: la escala 4 de un monto en millones, el decimal fijo de Power BI.
UNIDADES_POR_MILLON = 10_000
CENTIMO_DE_MILLON = Decimal("0.01")

# Eje de meses: el índice 0 es diciembre de 2024, que solo aporta saldos de apertura.
MESES = tuple(date(2024 + (11 + indice) // 12, (11 + indice) % 12 + 1, 1) for indice in range(25))
MES_CIERRE_2025 = 12
MES_CORTE = 21
MESES_REALES = range(1, MES_CORTE + 1)
ENE_SET_2025 = range(1, 10)
OCT_DIC_2025 = range(10, 13)
ANIO_2025 = range(1, 13)
ENE_SET_2026 = range(13, MES_CORTE + 1)
OCT_DIC_2026 = range(MES_CORTE + 1, 25)


@dataclass(frozen=True)
class Calibracion:
    """Contenido de ``calibracion.toml``.

    Attributes:
        datos: el documento tal como lo lee ``tomllib``.
    """

    datos: Mapping[str, Any]

    def serie(self, codigo: str, periodo: str) -> Decimal:
        """Devuelve el valor de una serie del BCRP.

        Args:
            codigo: código de la serie.
            periodo: ``AAAA-MM`` o ``AAAA``.

        Returns:
            El valor, sin pasar por coma flotante.

        Raises:
            KeyError: si la serie o el período no están en la calibración.
        """
        return Decimal(self.datos["serie"][codigo]["valores"][periodo])

    def serie_del_mes(self, codigo: str, indice_mes: int) -> Decimal:
        """Devuelve el valor de una serie mensual en un mes del eje.

        Args:
            codigo: código de la serie.
            indice_mes: posición en ``MESES``.

        Returns:
            El valor.
        """
        return self.serie(codigo, MESES[indice_mes].strftime("%Y-%m"))

    @property
    def productos(self) -> list[Mapping[str, Any]]:
        """Parámetros de cada producto, en el orden de su clave."""
        return self.datos["producto"]


@dataclass(frozen=True)
class Metas:
    """Cifras de control que el generador alcanza exactas, en unidades de 100 soles.

    Attributes:
        colocaciones_corte: saldo de colocaciones a setiembre de 2026 (C4).
        atrasada_corte: cartera atrasada a setiembre de 2026 (C5).
        utilidad_ene_set_2025: utilidad real de enero a setiembre de 2025 (C2).
        utilidad_2025: utilidad real de 2025 (C3).
        utilidad_ene_set_2026: utilidad real de enero a setiembre de 2026 (C1).
        patrimonio_apertura: patrimonio de diciembre de 2024, deducido.
        dividendo_2025: dividendo pagado en marzo de 2025.
        dividendo_2026: dividendo pagado en marzo de 2026.
    """

    colocaciones_corte: int
    atrasada_corte: int
    utilidad_ene_set_2025: int
    utilidad_2025: int
    utilidad_ene_set_2026: int
    patrimonio_apertura: int
    dividendo_2025: int
    dividendo_2026: int


def cargar_calibracion(ruta: Path = RUTA_CALIBRACION) -> Calibracion:
    """Lee el archivo de calibración.

    Args:
        ruta: el TOML.

    Returns:
        La calibración.
    """
    with ruta.open("rb") as archivo:
        return Calibracion(tomllib.load(archivo))


def redondear(valor: Decimal, paso: Decimal = CENTIMO_DE_MILLON) -> Decimal:
    """Redondea con la mitad hacia arriba, como las cifras de la spec.

    Args:
        valor: el número.
        paso: precisión, como ``Decimal("0.01")``.

    Returns:
        El número redondeado.
    """
    return valor.quantize(paso, ROUND_HALF_UP)


def a_unidades(millones: Decimal | str) -> int:
    """Convierte un monto en millones de soles a unidades de 100 soles.

    Args:
        millones: el monto.

    Returns:
        Las unidades.

    Raises:
        ValueError: si el monto tiene más precisión que una unidad.
    """
    unidades = Decimal(millones) * UNIDADES_POR_MILLON
    if unidades != unidades.to_integral_value():
        raise ValueError(f"Monto inválido en la calibración: {millones}")
    return int(unidades)


def derivar_metas(calibracion: Calibracion) -> Metas:
    """Deriva las cifras C1 a C5 y las del patrimonio como las define la spec.

    Args:
        calibracion: la calibración.

    Returns:
        Las metas.
    """
    escala = Decimal(calibracion.datos["sector"]["escala"])
    patrimonio = calibracion.datos["patrimonio"]
    pago = Decimal(patrimonio["dividendo"])

    def utilidad(periodo: str) -> Decimal:
        return redondear(escala * calibracion.serie("PN07782EM", periodo))

    credito = calibracion.serie("PN00552MM", "2026-09") + calibracion.serie(
        "PN00573MM", "2026-09"
    ) * calibracion.serie("PN01210PM", "2026-09")
    colocaciones = redondear(escala * credito)
    atrasada = redondear(colocaciones * calibracion.serie("PN07746EM", "2026-09") / 100)
    # El dividendo de 2025 sale de la serie sin redondear, porque 2024 no es una cifra de control;
    # el de 2026, de C3 ya redondeada. Así los define la spec.
    dividendo_2025 = redondear(escala * calibracion.serie("PN07782EM", "2024-12") * pago)
    dividendo_2026 = redondear(utilidad("2025-12") * pago)
    apertura = Decimal(patrimonio["cierre_2025"]) - utilidad("2025-12") + dividendo_2025
    return Metas(
        colocaciones_corte=a_unidades(colocaciones),
        atrasada_corte=a_unidades(atrasada),
        utilidad_ene_set_2025=a_unidades(utilidad("2025-09")),
        utilidad_2025=a_unidades(utilidad("2025-12")),
        utilidad_ene_set_2026=a_unidades(utilidad("2026-09")),
        patrimonio_apertura=a_unidades(apertura),
        dividendo_2025=a_unidades(dividendo_2025),
        dividendo_2026=a_unidades(dividendo_2026),
    )
