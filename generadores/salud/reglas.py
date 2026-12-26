"""Aplica las reglas de fecha de la spec, iguales en Python, T-SQL y DAX.

Entradas  : fechas de ingreso, salida, contrato y plaza.
Salidas   : vigencia, permanencia, tramo de antigüedad y ventanas de 12 meses.
"""

import calendar
from datetime import date, timedelta

MESES_POR_ANIO = 12
# Borde superior de cada tramo de antigüedad, en meses; el cuarto no tiene borde.
BORDES_TRAMO = (3, 12, 36)
UN_DIA = timedelta(days=1)


def sumar_meses(fecha: date, meses: int) -> date:
    """Suma meses conservando el día, o el último del mes de destino si no lo tiene.

    Args:
        fecha: el día de partida.
        meses: cantidad de meses; puede ser negativa.

    Returns:
        El día de destino.
    """
    anio, mes = divmod(fecha.year * MESES_POR_ANIO + fecha.month - 1 + meses, MESES_POR_ANIO)
    ultimo = calendar.monthrange(anio, mes + 1)[1]
    return date(anio, mes + 1, min(fecha.day, ultimo))


def cerrar_mes(fecha: date) -> date:
    """Devuelve el último día del mes de una fecha.

    Args:
        fecha: un día.

    Returns:
        El último día de su mes.
    """
    return fecha.replace(day=calendar.monthrange(fecha.year, fecha.month)[1])


def listar_cierres(desde: date, hasta: date) -> list[date]:
    """Lista los fines de mes de un rango.

    Args:
        desde: un día del primer mes.
        hasta: un día del último mes.

    Returns:
        Los fines de mes en orden.
    """
    cierres = []
    cierre = cerrar_mes(desde)
    while cierre <= cerrar_mes(hasta):
        cierres.append(cierre)
        cierre = cerrar_mes(cierre + UN_DIA)
    return cierres


def restar_anios_de_cierre(cierre: date, anios: int) -> date:
    """Corre un fin de mes hacia atrás en años enteros.

    Args:
        cierre: un fin de mes.
        anios: cantidad de años.

    Returns:
        El fin de mes del mismo mes, esos años antes.
    """
    return cerrar_mes(sumar_meses(cierre, -MESES_POR_ANIO * anios))


def esta_en_ventana(fecha: date | None, cierre: date) -> bool:
    """Indica si una fecha cae en los 12 meses que terminan en un cierre.

    Args:
        fecha: el día, o vacío.
        cierre: fin de mes que cierra la ventana.

    Returns:
        Verdadero si la fecha está en la ventana.
    """
    return fecha is not None and restar_anios_de_cierre(cierre, 1) < fecha <= cierre


def esta_vigente(ingreso: date, salida: date | None, corte: date) -> bool:
    """Indica si una persona cuenta en la dotación; quien sale ese día ya no cuenta.

    Args:
        ingreso: primer día de trabajo.
        salida: último día, o vacío.
        corte: día que se mide.

    Returns:
        Verdadero si está vigente.
    """
    return ingreso <= corte and (salida is None or salida > corte)


def sigue_al_mes(ingreso: date, salida: date | None, meses: int) -> bool:
    """Indica si una persona seguía los meses indicados después de ingresar.

    Args:
        ingreso: primer día de trabajo.
        salida: último día, o vacío.
        meses: meses cumplidos que se miden.

    Returns:
        Verdadero si no tiene salida o sale después de esa fecha.
    """
    return salida is None or salida > sumar_meses(ingreso, meses)


def ubicar_tramo(ingreso: date, salida: date) -> int:
    """Ubica una salida en su tramo de antigüedad.

    Args:
        ingreso: primer día de trabajo.
        salida: último día.

    Returns:
        1 hasta 3 meses, 2 hasta 12, 3 hasta 36 y 4 para el resto.
    """
    for posicion, borde in enumerate(BORDES_TRAMO, start=1):
        if salida <= sumar_meses(ingreso, borde):
            return posicion
    return len(BORDES_TRAMO) + 1


def calcular_fin_efectivo(vencimiento: date | None, salida: date | None) -> date | None:
    """Devuelve el menor entre el vencimiento de un contrato y la salida de la persona.

    Args:
        vencimiento: fin pactado, o vacío si es indeterminado.
        salida: último día de la persona, o vacío.

    Returns:
        El fin efectivo, o vacío si no tiene fin.
    """
    fines = [fecha for fecha in (vencimiento, salida) if fecha is not None]
    return min(fines, default=None)


def es_contrato_vigente(inicio: date, fin_efectivo: date | None, corte: date) -> bool:
    """Indica si un contrato está vigente en un día, con los dos extremos incluidos.

    Args:
        inicio: primer día del contrato.
        fin_efectivo: último día, o vacío.
        corte: día que se mide.

    Returns:
        Verdadero si está vigente.
    """
    return inicio <= corte and (fin_efectivo is None or corte <= fin_efectivo)


def esta_abierta(apertura: date, cobertura: date | None, corte: date) -> bool:
    """Indica si una plaza está por cubrir en un día.

    Args:
        apertura: día en que se abre.
        cobertura: día en que ingresa quien la cubre, o vacío.
        corte: día que se mide.

    Returns:
        Verdadero si ya se abrió y todavía no se cubre.
    """
    return apertura <= corte and (cobertura is None or cobertura > corte)
