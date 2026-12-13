"""Obtiene el archivo de UCI 697 y lo verifica contra las huellas firmadas en la spec.

Entradas  : el ZIP público de UCI, o la copia ya verificada de la carpeta de origen.
Salidas   : ``<carpeta>/uci_697.zip`` y los bytes de ``data.csv``; si una huella no coincide, no
            escribe nada.
"""

import hashlib
import io
import logging
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx2


@dataclass(frozen=True)
class Huella:
    """Tamaño y sha256 que un archivo tiene que dar.

    Attributes:
        tamano: bytes del archivo.
        sha256: huella en hexadecimal.
    """

    tamano: int
    sha256: str


URL_ORIGEN = (
    "https://archive.ics.uci.edu/static/public/697/"
    "predict+students+dropout+and+academic+success.zip"
)
NOMBRE_ZIP = "uci_697.zip"
NOMBRE_CSV = "data.csv"
# Cifra de control C1 de la spec de educación.
HUELLA_ZIP = Huella(533_344, "e90e55fd65ec462ae283ebeb2cca409319e3460ed898d8754f62fb35cc83a65d")
HUELLA_CSV = Huella(533_230, "3ef126de5cefff26eb11fbb4237f1a1401cb64b488e2f1d598c23cedeb4c45ae")
TIEMPO_LIMITE_SEGUNDOS = 60
INTENTOS_DESCARGA = 3

logger = logging.getLogger(__name__)


class OrigenInvalidoError(Exception):
    """El archivo de origen no se pudo obtener o no es el que firma la spec."""


def verificar(contenido: bytes, huella: Huella, nombre: str) -> None:
    """Exige que el contenido tenga el tamaño y el sha256 firmados.

    Args:
        contenido: bytes del archivo.
        huella: lo que tiene que dar.
        nombre: nombre del archivo, para el mensaje.

    Raises:
        OrigenInvalidoError: si el tamaño o el sha256 no coinciden.
    """
    sha256 = hashlib.sha256(contenido).hexdigest()
    if (len(contenido), sha256) != (huella.tamano, huella.sha256):
        raise OrigenInvalidoError(
            f"Huella inválida en {nombre}: {len(contenido)} bytes, sha256 {sha256}"
        )


def extraer_csv(contenido_zip: bytes) -> bytes:
    """Verifica el ZIP, saca ``data.csv`` y lo verifica.

    Args:
        contenido_zip: bytes del ZIP.

    Returns:
        Los bytes de ``data.csv``.

    Raises:
        OrigenInvalidoError: si el ZIP o el CSV no son los firmados.
    """
    verificar(contenido_zip, HUELLA_ZIP, NOMBRE_ZIP)
    with zipfile.ZipFile(io.BytesIO(contenido_zip)) as archivo:
        contenido_csv = archivo.read(NOMBRE_CSV)
    verificar(contenido_csv, HUELLA_CSV, NOMBRE_CSV)
    return contenido_csv


def descargar_zip() -> bytes:
    """Descarga el ZIP de UCI, con plazo y reintentos.

    Returns:
        Los bytes recibidos, sin verificar.

    Raises:
        OrigenInvalidoError: si ningún intento responde.
    """
    for intento in range(1, INTENTOS_DESCARGA + 1):
        try:
            respuesta = httpx2.get(
                URL_ORIGEN, timeout=TIEMPO_LIMITE_SEGUNDOS, follow_redirects=True
            )
            respuesta.raise_for_status()
            return respuesta.content
        except httpx2.HTTPError as error:
            logger.warning("Descarga de UCI: intento %d falló: %s", intento, error)
            ultimo = error
    raise OrigenInvalidoError(f"No se pudo descargar {NOMBRE_ZIP}: {ultimo}") from ultimo


def obtener_csv(carpeta: Path, descargar: Callable[[], bytes] = descargar_zip) -> bytes:
    """Devuelve ``data.csv``, desde la copia verificada o descargándolo.

    Args:
        carpeta: donde queda la copia del ZIP.
        descargar: función que trae el ZIP.

    Returns:
        Los bytes de ``data.csv``.

    Raises:
        OrigenInvalidoError: si lo descargado no es lo firmado.
    """
    ruta = carpeta / NOMBRE_ZIP
    if ruta.is_file():
        try:
            return extraer_csv(ruta.read_bytes())
        except OrigenInvalidoError as error:
            logger.warning("Copia local descartada: %s", error)
    contenido_zip = descargar()
    contenido_csv = extraer_csv(contenido_zip)
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(contenido_zip)
    return contenido_csv
