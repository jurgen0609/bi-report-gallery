"""Define la falla de una capa del gate y recorta la salida que la explica.

Entradas  : la causa y la salida de una herramienta.
Salidas   : la excepción ``CapaFallidaError``.
"""

LINEAS_SALIDA = 25


def ultimas_lineas(texto: str, cantidad: int = LINEAS_SALIDA) -> str:
    """Devuelve las últimas líneas no vacías de un texto.

    Args:
        texto: salida de una herramienta.
        cantidad: líneas a conservar.

    Returns:
        Las líneas, unidas por saltos de línea.
    """
    lineas = [linea for linea in texto.splitlines() if linea.strip()]
    return "\n".join(lineas[-cantidad:])


class CapaFallidaError(Exception):
    """Una capa no pasa: lleva la causa en una línea y la salida que la explica."""

    def __init__(self, detalle: str, salida: str = "") -> None:
        """Guarda la causa y la salida.

        Args:
            detalle: causa en una línea.
            salida: últimas líneas de la herramienta, si hay.
        """
        super().__init__(detalle)
        self.detalle = detalle
        self.salida = salida
