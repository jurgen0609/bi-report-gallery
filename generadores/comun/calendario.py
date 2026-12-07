"""Construye la dimensión de fechas que comparten los sectores.

Entradas  : la primera y la última fecha.
Salidas   : una tabla de Arrow; una fila por día.
"""

from datetime import date, timedelta

import pyarrow as pa

NOMBRES_MES = (
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Setiembre",
    "Octubre", "Noviembre", "Diciembre",
)  # fmt: skip
NOMBRES_DIA = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo")

ESQUEMA_CALENDARIO = pa.schema(
    [
        ("IdFecha", pa.int32()),
        ("Fecha", pa.date32()),
        ("Anio", pa.int16()),
        ("NumeroMes", pa.int8()),
        ("NombreMes", pa.string()),
        ("NumeroDiaSemana", pa.int8()),
        ("NombreDia", pa.string()),
        ("PrimerDiaMes", pa.date32()),
    ]
)


def calcular_id_fecha(fecha: date) -> int:
    """Convierte una fecha en su clave entera ``AAAAMMDD``.

    Args:
        fecha: el día.

    Returns:
        La clave.
    """
    return fecha.year * 10_000 + fecha.month * 100 + fecha.day


def construir_calendario(desde: date, hasta: date) -> pa.Table:
    """Arma la dimensión de fechas de un rango cerrado.

    Args:
        desde: primer día.
        hasta: último día, incluido.

    Returns:
        La tabla con ``ESQUEMA_CALENDARIO``.

    Raises:
        ValueError: si el rango está invertido.
    """
    if hasta < desde:
        raise ValueError(f"Rango inválido en el calendario: {desde} a {hasta}")
    fechas = [desde + timedelta(days=dia) for dia in range((hasta - desde).days + 1)]
    filas = [
        {
            "IdFecha": calcular_id_fecha(fecha),
            "Fecha": fecha,
            "Anio": fecha.year,
            "NumeroMes": fecha.month,
            "NombreMes": NOMBRES_MES[fecha.month - 1],
            "NumeroDiaSemana": fecha.isoweekday(),
            "NombreDia": NOMBRES_DIA[fecha.weekday()],
            "PrimerDiaMes": fecha.replace(day=1),
        }
        for fecha in fechas
    ]
    return pa.Table.from_pylist(filas, schema=ESQUEMA_CALENDARIO)
