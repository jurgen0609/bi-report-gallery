"""Define el cubo de montos que comparten el resultado, el plan y el forecast.

Entradas  : un arreglo entero de forma ``FORMA`` (mes, agencia, producto y rubro).
Salidas   : sus celdas distintas de cero como columnas de un hecho mensual.
"""

from collections.abc import Sequence

import numpy as np

from generadores.banca.calibracion import MESES
from generadores.banca.dimensiones import ID_RUBRO, RUBROS

# Los totales del estado de resultados son medidas: el cubo solo guarda líneas y metas.
CODIGOS = tuple(codigo for codigo, _, _, _, es_total, _, _ in RUBROS if not es_total)
RANURA = {codigo: posicion for posicion, codigo in enumerate(CODIGOS)}
RANURAS_RESULTADO = [RANURA[c] for c in CODIGOS if not c.startswith("meta_")]
RANURAS_META = [RANURA[c] for c in CODIGOS if c.startswith("meta_")]
RANURAS_SALDO = [RANURA[codigo] for codigo, *_, es_saldo in RUBROS if es_saldo]
CANTIDAD_AGENCIAS = 121
CANTIDAD_PRODUCTOS = 4
SIN_PRODUCTO = CANTIDAD_PRODUCTOS
FORMA = (len(MESES), CANTIDAD_AGENCIAS, CANTIDAD_PRODUCTOS + 1, len(CODIGOS))


def crear_cubo() -> np.ndarray:
    """Crea un cubo en cero.

    Returns:
        El arreglo de enteros de forma ``FORMA``.
    """
    return np.zeros(FORMA, dtype=np.int64)


def calcular_id_mes(indice_mes: int) -> int:
    """Devuelve la clave de fecha del primer día de un mes del eje.

    Args:
        indice_mes: posición en ``MESES``.

    Returns:
        La clave ``AAAAMM01``.
    """
    mes = MESES[indice_mes]
    return mes.year * 10_000 + mes.month * 100 + 1


def calcular_utilidad_mensual(cubo: np.ndarray) -> np.ndarray:
    """Suma las líneas del estado de resultados de cada mes.

    Args:
        cubo: montos con su signo.

    Returns:
        La utilidad neta de cada mes del eje.
    """
    return cubo[..., RANURAS_RESULTADO].sum(axis=(1, 2, 3))


def extraer_filas(
    cubo: np.ndarray, meses: Sequence[int], ranuras: Sequence[int]
) -> dict[str, np.ndarray]:
    """Convierte las celdas distintas de cero en filas.

    Args:
        cubo: el cubo.
        meses: posiciones del eje de meses que salen.
        ranuras: rubros que salen.

    Returns:
        Las columnas ``IdFecha``, ``IdAgencia``, ``IdProducto``, ``IdRubro`` y ``Unidades``.
    """
    recorte = cubo[np.ix_(list(meses), range(FORMA[1]), range(FORMA[2]), list(ranuras))]
    mes, agencia, producto, rubro = np.nonzero(recorte)
    claves_mes = np.array([calcular_id_mes(indice) for indice in meses])
    claves_rubro = np.array([ID_RUBRO[CODIGOS[ranura]] for ranura in ranuras])
    return {
        "IdFecha": claves_mes[mes],
        "IdAgencia": agencia,
        "IdProducto": producto + 1,
        "IdRubro": claves_rubro[rubro],
        "Unidades": recorte[mes, agencia, producto, rubro],
    }
