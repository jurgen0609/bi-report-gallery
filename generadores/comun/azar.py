"""Entrega azar reproducible: una semilla y un flujo independiente por tabla.

Entradas  : la semilla del sector y el nombre del flujo.
Salidas   : un generador de NumPy y repartos enteros que suman exacto.
"""

import hashlib
from collections.abc import Sequence

import numpy as np

BYTES_SEMILLA = 16
# Con totales de hasta 4e9 unidades, el producto cabe en 64 bits.
PRECISION_PESOS = 10**9


def crear_azar(semilla: int, flujo: str) -> np.random.Generator:
    """Crea el generador de un flujo.

    Cada flujo deriva su propia semilla: agregar una tabla no cambia los datos de las demás.

    Args:
        semilla: semilla única del sector.
        flujo: nombre estable del flujo, como ``venta.monto``.

    Returns:
        Un generador que repite la misma secuencia con los mismos argumentos.
    """
    huella = hashlib.sha256(f"{semilla}:{flujo}".encode()).digest()
    return np.random.Generator(np.random.PCG64(int.from_bytes(huella[:BYTES_SEMILLA], "big")))


def repartir_a_la_mayor(total: int, pesos: np.ndarray) -> np.ndarray:
    """Reparte un entero según pesos y deja el residuo del redondeo en la parte más grande.

    Los pesos pasan a enteros antes de repartir: la suma en coma flotante puede cambiar de último
    bit entre procesadores y mover una unidad.

    Args:
        total: cantidad a repartir; un total negativo reparte su magnitud con el signo.
        pesos: peso relativo de cada parte, en un arreglo de una dimensión.

    Returns:
        Una cantidad entera por peso; la suma es exactamente ``total``.

    Raises:
        ValueError: si algún peso es negativo o ninguno es mayor que cero.
    """
    if pesos.size == 0 or pesos.min() < 0 or pesos.max() <= 0:
        raise ValueError(f"Reparto inválido en total {total}: pesos sin parte positiva")
    enteros = np.rint(pesos / pesos.max() * PRECISION_PESOS).astype(np.int64)
    partes = abs(total) * enteros // enteros.sum()
    partes[np.argmax(enteros)] += abs(total) - partes.sum()
    return partes if total >= 0 else -partes


def repartir_entero(total: int, pesos: Sequence[float]) -> list[int]:
    """Reparte un entero según pesos, por restos mayores, sin perder unidades.

    Args:
        total: cantidad a repartir, como un presupuesto en céntimos.
        pesos: peso relativo de cada parte.

    Returns:
        Una cantidad por peso; la suma es exactamente ``total``.

    Raises:
        ValueError: si el total es negativo o los pesos no suman más que cero.
    """
    suma = sum(pesos)
    if total < 0 or suma <= 0 or any(peso < 0 for peso in pesos):
        raise ValueError(f"Reparto inválido en total {total} y pesos {list(pesos)}")
    exactas = [total * peso / suma for peso in pesos]
    partes = [int(exacta) for exacta in exactas]
    # El desempate por posición mantiene el resultado estable entre corridas.
    orden = sorted(range(len(pesos)), key=lambda i: (partes[i] - exactas[i], i))
    for indice in orden[: total - sum(partes)]:
        partes[indice] += 1
    return partes
