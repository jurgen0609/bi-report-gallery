"""Busca, recorta y comprime las fotos de categoría de un reporte, con su licencia y su crédito.

Entradas  : con ``buscar``, pares ``categoria=término`` y la red hacia api.openverse.org; con
            ``preparar``, un manifiesto ``fotos.json`` y las fotos elegidas que nombra, en su misma
            carpeta.
Salidas   : con ``buscar``, ``candidatas/<categoria>-<n>.jpg`` y ``candidatas.json``, una entrada
            por foto con la forma del manifiesto; con ``preparar``, ``fotos.csv`` (una fila por
            foto, con la imagen como texto base64), ``recortes/<id>.jpg`` (las mismas imágenes,
            para el prototipo) y ``CREDITOS.md`` (un crédito por foto).
Ejecución : ``.venv/Scripts/python -m herramientas.fotos buscar --salida <carpeta> <par>...``
            y ``.venv/Scripts/python -m herramientas.fotos preparar <carpeta>/fotos.json``;
            reejecutable, reescribe sus salidas.
"""

import argparse
import base64
import csv
import io
import json
import logging
import subprocess
import urllib.parse
from pathlib import Path

from PIL import Image, ImageOps

URL_API = "https://api.openverse.org/v1/images/"
AGENTE_HTTP = "bi-report-gallery/1.0"
# Licencias que permiten reusar la foto con su crédito. Una foto con otra licencia no entra.
LICENCIAS_ABIERTAS = frozenset({"cc0", "pdm", "by", "by-sa"})
CANDIDATAS_POR_CATEGORIA = 6
RESULTADOS_POR_PAGINA = "20"
# Una celda de texto del modelo admite unos 32 mil caracteres: 23 KB en base64 son unos 30.7 mil.
MAXIMO_BYTES = 23_000
ANCHO_POR_DEFECTO = 640
ALTO_POR_DEFECTO = 192
CALIDAD_INICIAL = 85
CALIDAD_MINIMA = 40
PASO_CALIDAD = 5
# Si ni la calidad mínima alcanza, la foto se reduce y se vuelve a intentar.
FACTOR_REDUCCION = 0.9
REDUCCIONES_MAXIMAS = 6
PREFIJO_DATA_URI = "data:image/jpeg;base64,"
# Separación entre las 4 fotos de un mosaico, en píxeles del recorte final.
SEPARACION_MOSAICO = 4
FOTOS_POR_MOSAICO = 4
COLUMNAS_CSV = ["IdFoto", "Categoria", "Foto", "Bytes"]
SEGUNDOS_ESPERA_CURL = "40"

logger = logging.getLogger(__name__)


def pedir(url: str, destino: Path | None = None) -> bytes:
    """Descarga una URL con curl y devuelve el cuerpo, o lo guarda en el destino.

    curl valida contra el almacén de certificados del sistema; el SSL de Python falla con
    algunos hosts en esta máquina.

    Args:
        url: dirección https a descargar.
        destino: archivo donde guardar el cuerpo; si falta, el cuerpo se devuelve.

    Returns:
        El cuerpo de la respuesta, o vacío si se guardó en el destino.

    Raises:
        ValueError: si la dirección no es https.
        subprocess.CalledProcessError: si curl no obtiene una respuesta correcta.
    """
    if not url.startswith("https://"):
        raise ValueError(f"Dirección inválida: {url}")
    comando = ["curl", "-s", "-L", "--fail", "--max-time", SEGUNDOS_ESPERA_CURL]
    comando += ["-A", AGENTE_HTTP, url]
    if destino:
        comando += ["-o", str(destino)]
    return subprocess.run(comando, capture_output=True, check=True).stdout  # noqa: S603


def buscar_candidatas(categoria: str, termino: str, carpeta: Path) -> list[dict]:
    """Busca fotos apaisadas con licencia abierta y descarga la miniatura de cada candidata.

    Args:
        categoria: nombre corto de la categoría, usado en el nombre del archivo.
        termino: texto de búsqueda en inglés.
        carpeta: carpeta donde se guardan las miniaturas.

    Returns:
        Las candidatas con la forma de una entrada del manifiesto.
    """
    parametros = {
        "q": termino,
        "license": ",".join(sorted(LICENCIAS_ABIERTAS)),
        "aspect_ratio": "wide",
        "page_size": RESULTADOS_POR_PAGINA,
        "mature": "false",
    }
    resultados = json.loads(pedir(f"{URL_API}?{urllib.parse.urlencode(parametros)}"))["results"]
    candidatas: list[dict] = []
    for foto in resultados:
        if len(candidatas) == CANDIDATAS_POR_CATEGORIA:
            break
        identificador = f"{categoria}-{len(candidatas) + 1}"
        try:
            pedir(foto["thumbnail"], carpeta / f"{identificador}.jpg")
        except subprocess.CalledProcessError:
            logger.warning("%s: la miniatura no se descargó, se salta", identificador)
            continue
        candidatas.append(
            {
                "id": identificador,
                "categoria": categoria,
                "archivo": f"{identificador}.jpg",
                "titulo": foto["title"],
                "licencia": f"{foto['license']} {foto['license_version']}",
                "atribucion": foto["attribution"],
                "origen": foto["foreign_landing_url"],
            }
        )
    return candidatas


def validar_entrada(entrada: dict) -> None:
    """Comprueba que una entrada del manifiesto tenga lo que exige el reuso de la foto.

    Args:
        entrada: una foto del manifiesto.

    Raises:
        ValueError: si falta un campo, la licencia no es abierta o el mosaico no trae 4 fotos.
    """
    imagen = "mosaico" if "mosaico" in entrada else "archivo"
    for campo in ("id", "categoria", imagen, "licencia", "atribucion", "origen"):
        if not entrada.get(campo):
            raise ValueError(f"Foto inválida en el manifiesto, falta {campo}: {entrada}")
    if imagen == "mosaico" and len(entrada["mosaico"]) != FOTOS_POR_MOSAICO:
        raise ValueError(f"El mosaico {entrada['id']} lleva {FOTOS_POR_MOSAICO} fotos")
    licencia = entrada["licencia"].split()[0].lower()
    if licencia not in LICENCIAS_ABIERTAS:
        raise ValueError(f"Licencia no admitida en {entrada['id']}: {entrada['licencia']}")


def recortar(
    imagen: Image.Image, ancho: int, alto: int, centro: tuple[float, float]
) -> Image.Image:
    """Recorta la foto a la proporción de la tarjeta y la lleva a su tamaño.

    Args:
        imagen: foto de origen.
        ancho: ancho final en píxeles.
        alto: alto final en píxeles.
        centro: punto de interés, de 0 a 1 en cada eje; (0.5, 0.5) es el centro.

    Returns:
        La foto recortada, en RGB.
    """
    return ImageOps.fit(imagen.convert("RGB"), (ancho, alto), Image.Resampling.LANCZOS, 0, centro)


def componer_mosaico(rutas: list[Path], ancho: int, alto: int) -> Image.Image:
    """Arma una foto con otras 4, en dos filas de dos, para la tarjeta que reúne a todas.

    Args:
        rutas: archivos de las 4 fotos, por filas.
        ancho: ancho final en píxeles.
        alto: alto final en píxeles.

    Returns:
        El mosaico en RGB, con una separación negra entre fotos.
    """
    celda = ((ancho - SEPARACION_MOSAICO) // 2, (alto - SEPARACION_MOSAICO) // 2)
    mosaico = Image.new("RGB", (ancho, alto))
    for indice, ruta in enumerate(rutas):
        fila, columna = divmod(indice, 2)
        esquina = (
            columna * (celda[0] + SEPARACION_MOSAICO),
            fila * (celda[1] + SEPARACION_MOSAICO),
        )
        with Image.open(ruta) as origen:
            mosaico.paste(recortar(origen, *celda, (0.5, 0.5)), esquina)
    return mosaico


def comprimir(imagen: Image.Image, maximo_bytes: int) -> tuple[bytes, int]:
    """Codifica la foto en JPEG con la mayor calidad que cabe en el máximo.

    Baja la calidad de a un paso; si la mínima no alcanza, reduce la foto y repite.

    Args:
        imagen: foto ya recortada.
        maximo_bytes: tamaño máximo del JPEG.

    Returns:
        El JPEG y la calidad con la que entró.

    Raises:
        ValueError: si ninguna reducción lo hace caber en el máximo.
    """
    actual = imagen
    for _ in range(REDUCCIONES_MAXIMAS + 1):
        for calidad in range(CALIDAD_INICIAL, CALIDAD_MINIMA - 1, -PASO_CALIDAD):
            salida = io.BytesIO()
            actual.save(salida, "JPEG", quality=calidad, optimize=True, progressive=True)
            if salida.tell() <= maximo_bytes:
                return salida.getvalue(), calidad
        reducida = (
            round(actual.width * FACTOR_REDUCCION),
            round(actual.height * FACTOR_REDUCCION),
        )
        actual = actual.resize(reducida, Image.Resampling.LANCZOS)
    raise ValueError(f"La foto no cabe en {maximo_bytes} bytes")


def codificar(jpeg: bytes) -> str:
    """Convierte un JPEG en el texto que lleva la celda del modelo.

    Args:
        jpeg: bytes de la imagen.

    Returns:
        Un data URI base64, que Deneb y HTML Content leen como imagen.
    """
    return PREFIJO_DATA_URI + base64.b64encode(jpeg).decode("ascii")


def preparar_foto(entrada: dict, carpeta: Path, ancho: int, alto: int, maximo: int) -> dict:
    """Recorta y comprime una foto del manifiesto.

    Args:
        entrada: foto del manifiesto, con ``centro`` opcional; o un mosaico, con los archivos de
            sus 4 fotos en ``mosaico`` en lugar de ``archivo``.
        carpeta: carpeta del manifiesto, donde está el archivo de origen.
        ancho: ancho final en píxeles.
        alto: alto final en píxeles.
        maximo: tamaño máximo del JPEG en bytes.

    Returns:
        Una fila de ``fotos.csv``, con la calidad usada.
    """
    validar_entrada(entrada)
    if "mosaico" in entrada:
        rutas = [carpeta / archivo for archivo in entrada["mosaico"]]
        recorte = componer_mosaico(rutas, ancho, alto)
    else:
        centro = tuple(entrada.get("centro", (0.5, 0.5)))
        with Image.open(carpeta / entrada["archivo"]) as origen:
            recorte = recortar(origen, ancho, alto, centro)
    jpeg, calidad = comprimir(recorte, maximo)
    logger.info("Preparada %s: %d bytes, calidad %d", entrada["id"], len(jpeg), calidad)
    return {
        "IdFoto": entrada["id"],
        "Categoria": entrada["categoria"],
        "Foto": codificar(jpeg),
        "Bytes": len(jpeg),
    }


def escribir_csv(filas: list[dict], ruta: Path) -> None:
    """Escribe la tabla de fotos en un CSV UTF-8 con saltos LF.

    Args:
        filas: filas devueltas por ``preparar_foto``.
        ruta: archivo destino.
    """
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_CSV, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(filas)


def escribir_recortes(filas: list[dict], carpeta: Path) -> None:
    """Escribe cada foto de la tabla como archivo JPEG, con los mismos bytes que su texto base64.

    Args:
        filas: filas devueltas por ``preparar_foto``.
        carpeta: carpeta destino; se crea si falta.
    """
    carpeta.mkdir(exist_ok=True)
    for fila in filas:
        jpeg = base64.b64decode(fila["Foto"].removeprefix(PREFIJO_DATA_URI))
        (carpeta / f"{fila['IdFoto']}.jpg").write_bytes(jpeg)


def escribir_creditos(entradas: list[dict], ruta: Path) -> None:
    """Escribe el archivo de créditos, uno por foto, con su licencia y su origen.

    Args:
        entradas: fotos del manifiesto.
        ruta: archivo destino.
    """
    lineas = ["# Créditos de las fotos", ""]
    lineas += [
        f"- `{foto['id']}`: {foto['atribucion']} Origen: {foto['origen']}" for foto in entradas
    ]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="")


def ejecutar_preparar(ruta_manifiesto: Path) -> int:
    """Prepara todas las fotos del manifiesto y escribe su tabla y sus créditos.

    Args:
        ruta_manifiesto: archivo ``fotos.json``.

    Returns:
        0 si todas las fotos caben en el máximo; 1 si alguna no.
    """
    manifiesto = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
    formato = manifiesto.get("formato", {})
    ancho = formato.get("ancho", ANCHO_POR_DEFECTO)
    alto = formato.get("alto", ALTO_POR_DEFECTO)
    maximo = formato.get("maximoBytes", MAXIMO_BYTES)
    carpeta = ruta_manifiesto.parent
    filas = []
    for entrada in manifiesto["fotos"]:
        try:
            filas.append(preparar_foto(entrada, carpeta, ancho, alto, maximo))
        except ValueError as error:
            logger.error("No se pudo preparar %s: %s", entrada.get("id"), error)
            return 1
    escribir_csv(filas, carpeta / "fotos.csv")
    escribir_recortes(filas, carpeta / "recortes")
    escribir_creditos(manifiesto["fotos"], carpeta / "CREDITOS.md")
    logger.info("Escritas %d fotos en %s", len(filas), carpeta / "fotos.csv")
    return 0


def ejecutar_buscar(pares: list[str], salida: Path) -> int:
    """Busca cada categoría recibida y escribe las candidatas con su licencia.

    Args:
        pares: elementos ``categoria=término``.
        salida: carpeta donde quedan las miniaturas y ``candidatas.json``.

    Returns:
        0 al terminar; 2 si algún par no tiene la forma pedida.
    """
    busquedas = [par.split("=", 1) for par in pares]
    if not busquedas or any(len(par) != 2 for par in busquedas):
        logger.error("Par inválido: se espera categoria=término, recibido %s", pares)
        return 2
    carpeta = salida / "candidatas"
    carpeta.mkdir(parents=True, exist_ok=True)
    candidatas = [
        foto
        for categoria, termino in busquedas
        for foto in buscar_candidatas(categoria, termino, carpeta)
    ]
    ruta = salida / "candidatas.json"
    ruta.write_text(json.dumps(candidatas, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Escritas %d candidatas en %s", len(candidatas), ruta)
    return 0


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: interpreta el subcomando y lo ejecuta.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        El código de salida del subcomando.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subcomandos = parser.add_subparsers(dest="orden", required=True)
    buscar = subcomandos.add_parser("buscar", help="busca candidatas en Openverse")
    buscar.add_argument("--salida", type=Path, required=True, help="carpeta de trabajo")
    buscar.add_argument("pares", nargs="+", help="categoria=término de búsqueda en inglés")
    preparar = subcomandos.add_parser("preparar", help="recorta, comprime y escribe la tabla")
    preparar.add_argument("manifiesto", type=Path, help="archivo fotos.json")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if opciones.orden == "buscar":
        return ejecutar_buscar(opciones.pares, opciones.salida)
    return ejecutar_preparar(opciones.manifiesto)


if __name__ == "__main__":
    raise SystemExit(main())
