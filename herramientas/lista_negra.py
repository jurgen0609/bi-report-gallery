"""Busca en lo versionado los términos que no pueden salir en un repo público.

Entradas  : la lista de términos y, opcional, las expresiones que se admiten; las dos viven fuera
            del repo y llegan por variables de entorno.
Salidas   : un ``archivo:línea`` por coincidencia, sin el término.
"""

import re
from collections.abc import Sequence
from pathlib import Path


def compilar_excepciones(lineas: Sequence[str]) -> list[re.Pattern[str]]:
    """Compila las expresiones admitidas.

    Args:
        lineas: una expresión regular por elemento; se saltan las vacías y las de ``#``.

    Returns:
        Los patrones, que comparan sin distinguir mayúsculas.
    """
    return [
        re.compile(linea.strip(), re.IGNORECASE)
        for linea in lineas
        if linea.strip() and not linea.lstrip().startswith("#")
    ]


def buscar_lista_negra(
    terminos: Sequence[str],
    raiz: Path,
    archivos: Sequence[str],
    excepciones: Sequence[re.Pattern[str]] = (),
) -> list[str]:
    """Busca los términos, sin distinguir mayúsculas, en los archivos de texto.

    Una excepción se retira de la línea antes de comparar: admite un texto concreto sin sacar el
    término de la lista.

    Args:
        terminos: términos prohibidos, uno por elemento.
        raiz: raíz del repo.
        archivos: rutas relativas a la raíz.
        excepciones: textos admitidos, de ``compilar_excepciones``.

    Returns:
        Un ``archivo:línea`` por coincidencia; nunca el término, que no puede salir del repo
        privado.
    """
    minusculas = [termino.casefold() for termino in terminos if termino.strip()]
    coincidencias = []
    for ruta in archivos:
        try:
            texto = (raiz / ruta).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for numero, linea in enumerate(texto.casefold().splitlines(), start=1):
            for excepcion in excepciones:
                linea = excepcion.sub(" ", linea)
            if any(termino in linea for termino in minusculas):
                coincidencias.append(f"{ruta}:{numero}")
    return coincidencias
