"""Valida cada archivo del PBIR y del PBIP contra el esquema que declara.

Entradas  : las carpetas ``pbip`` de los reportes y los esquemas publicados por Microsoft.
Salidas   : los errores por archivo, los esquemas sustituidos y los avisos.
"""

import json
import re
from collections.abc import Callable, Mapping, Sequence
from functools import cache
from pathlib import Path
from typing import Any, NamedTuple

import httpx2
from jsonschema.validators import validator_for
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7

from herramientas.resultado import CapaFallidaError

# Archivos del PBIP que declaran su esquema en $schema; .pbi/ es caché local de Desktop.
EXTENSIONES_PBIR = {".json", ".pbir", ".pbip", ".platform"}
CARPETA_CACHE_PBIP = ".pbi"
TIEMPO_LIMITE_ESQUEMA_SEGUNDOS = 30
HTTP_NO_ENCONTRADO = 404
# Versión de un esquema de Microsoft en su URL: .../<mayor>.<menor>.<parche>/schema*.json.
PATRON_VERSION_ESQUEMA = re.compile(r"/(\d+)\.(\d+)\.\d+/(schema[^/]*\.json)$")
ERRORES_POR_ARCHIVO = 3
# El esquema de temas valida visualStyles["*"] con un comodín que acepta cualquier valor: el bloque
# "*" se valida además copiado en cada tipo de visual.
MARCA_ESQUEMA_TEMA = "reportThemeSchema"
ESTILO_TODOS = "*"
SUFIJO_TEMA_TIPADO = " (bloque * por tipo de visual)"
PATRON_VISUAL_PBIR = "**/*.Report/definition/pages/*/visuals/*/visual.json"


class EsquemaNoPublicadoError(CapaFallidaError):
    """La URL de un esquema responde 404: Microsoft todavía no publica esa versión."""


class ValidacionEsquemas(NamedTuple):
    """Resultado de validar los documentos del PBIP contra sus esquemas.

    Attributes:
        problemas: una línea por error, con la ruta del archivo y la del dato.
        sustituciones: por cada esquema no publicado, la versión publicada usada en su lugar.
        avisos: una línea por propiedad que la versión sustituta no conoce.
    """

    problemas: list[str]
    sustituciones: dict[str, str]
    avisos: list[str]


def listar_documentos_pbir(carpeta: Path) -> dict[str, dict[str, Any]]:
    """Lee los archivos del PBIP que declaran su esquema.

    Args:
        carpeta: carpeta donde buscar los PBIP.

    Returns:
        Cada documento con ``$schema``, por su ruta relativa a la carpeta, con ``/``.

    Raises:
        CapaFallidaError: si un archivo no es JSON válido.
    """
    documentos = {}
    for ruta in sorted(carpeta.rglob("*")):
        relativa = ruta.relative_to(carpeta)
        if not ruta.is_file() or ruta.suffix not in EXTENSIONES_PBIR:
            continue
        if CARPETA_CACHE_PBIP in relativa.parts:
            continue
        try:
            documento = json.loads(ruta.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as error:
            raise CapaFallidaError(f"JSON inválido en {relativa.as_posix()}: {error}") from error
        if isinstance(documento, dict) and "$schema" in documento:
            documentos[relativa.as_posix()] = documento
    return documentos


def leer_tipos_visual(carpeta: Path) -> list[str]:
    """Lista los tipos de visual que usa el reporte.

    Args:
        carpeta: carpeta con los ``.Report`` del PBIP.

    Returns:
        Cada ``visualType`` una vez, en orden alfabético; un grupo de visuales no tiene tipo.
    """
    tipos = set()
    for ruta in carpeta.glob(PATRON_VISUAL_PBIR):
        if CARPETA_CACHE_PBIP in ruta.parts:
            continue
        visual = json.loads(ruta.read_text(encoding="utf-8-sig")).get("visual", {})
        if visual.get("visualType"):
            tipos.add(visual["visualType"])
    return sorted(tipos)


def tipar_temas(
    documentos: Mapping[str, Mapping[str, Any]], tipos: Sequence[str]
) -> dict[str, dict[str, Any]]:
    """Arma, por cada tema con bloque ``visualStyles["*"]["*"]``, una copia tipada para validar.

    Power BI aplica ese bloque a todo visual, pero el esquema lo acepta con un comodín sin tipos.
    La copia lo repite en ``visualStyles[<tipo>]["*"]``, donde el esquema sí tipa cada propiedad.
    Un tipo que el tema ya declara queda como está: su propio bloque ya se valida tipado.

    Args:
        documentos: documentos por ruta, cada uno con ``$schema``.
        tipos: tipos de visual del reporte.

    Returns:
        Las copias, por la ruta del tema seguida de ``SUFIJO_TEMA_TIPADO``.
    """
    copias = {}
    for ruta, documento in documentos.items():
        if MARCA_ESQUEMA_TEMA not in documento["$schema"]:
            continue
        estilos = documento.get("visualStyles", {})
        bloque = estilos.get(ESTILO_TODOS, {}).get(ESTILO_TODOS)
        if not bloque:
            continue
        tipados = {tipo: {ESTILO_TODOS: bloque} for tipo in tipos if tipo not in estilos}
        copias[ruta + SUFIJO_TEMA_TIPADO] = {**documento, "visualStyles": {**estilos, **tipados}}
    return copias


def versiones_anteriores(url: str) -> list[str]:
    """Arma las URL del mismo esquema con versión menor más baja, de la más alta a la más baja.

    Args:
        url: dirección del esquema, con su versión en la ruta.

    Returns:
        Las URL de ``<mayor>.<menor - 1>.0`` a ``<mayor>.0.0``; vacía si la URL no trae versión.
    """
    coincidencia = PATRON_VERSION_ESQUEMA.search(url)
    if coincidencia is None:
        return []
    mayor, menor, archivo = int(coincidencia[1]), int(coincidencia[2]), coincidencia[3]
    prefijo = url[: coincidencia.start()]
    return [f"{prefijo}/{mayor}.{anterior}.0/{archivo}" for anterior in range(menor - 1, -1, -1)]


def resolver_esquema(
    url: str, obtener_esquema: Callable[[str], dict[str, Any]]
) -> tuple[str, dict[str, Any]]:
    """Devuelve el esquema de una URL o, si no está publicado, el de la versión publicada más alta.

    Desktop escribe en ``$schema`` versiones que Microsoft publica después; la estructura de una
    versión menor anterior de la misma mayor es la base de la nueva.

    Args:
        url: dirección del esquema que declara el documento.
        obtener_esquema: devuelve el esquema de una URL.

    Returns:
        La URL usada y su esquema.

    Raises:
        EsquemaNoPublicadoError: si no hay ninguna versión publicada de la misma mayor.
    """
    try:
        return url, obtener_esquema(url)
    except EsquemaNoPublicadoError:
        for anterior in versiones_anteriores(url):
            try:
                return anterior, obtener_esquema(anterior)
            except EsquemaNoPublicadoError:
                continue
        raise


def validar_contra_esquemas(
    documentos: Mapping[str, Mapping[str, Any]], obtener_esquema: Callable[[str], dict[str, Any]]
) -> ValidacionEsquemas:
    """Valida cada documento contra el esquema que declara, o el publicado más cercano.

    Con un esquema sustituido se tolera solo la diferencia de versión: el documento se valida como
    si declarara la versión usada, y una propiedad que esa versión no conoce va a aviso. Cualquier
    otro error frena igual.

    Args:
        documentos: documentos por ruta, cada uno con ``$schema``.
        obtener_esquema: devuelve el esquema de una URL; también resuelve sus ``$ref``.

    Returns:
        Los errores, vacíos si todo es válido, los esquemas no publicados con su reemplazo y los
        avisos de propiedades nuevas.
    """
    registro = Registry(
        retrieve=lambda uri: Resource.from_contents(
            obtener_esquema(uri), default_specification=DRAFT7
        )
    )
    problemas = []
    sustituciones = {}
    avisos = []
    for ruta, documento in documentos.items():
        declarada = documento["$schema"]
        usada, esquema = resolver_esquema(declarada, obtener_esquema)
        sustituido = usada != declarada
        if sustituido:
            sustituciones[declarada] = usada
            documento = {**documento, "$schema": usada}
        validador = validator_for(esquema)(esquema, registry=registro)
        errores = sorted(validador.iter_errors(documento), key=lambda error: list(error.path))
        del_archivo = []
        for error in errores:
            ubicacion = f"{ruta}: /{'/'.join(map(str, error.path))}"
            if sustituido and error.validator == "additionalProperties":
                nuevas = sorted(set(error.instance) - set(error.schema.get("properties", {})))
                avisos.append(f"{ubicacion}: {', '.join(nuevas)} no existe en {usada}")
            else:
                del_archivo.append(f"{ubicacion}: {error.message}")
        problemas += del_archivo[:ERRORES_POR_ARCHIVO]
    return ValidacionEsquemas(problemas, sustituciones, avisos)


@cache
def descargar_esquema(url: str) -> dict[str, Any]:
    """Descarga un esquema de Microsoft una sola vez por corrida.

    Args:
        url: dirección del esquema.

    Returns:
        El esquema.

    Raises:
        EsquemaNoPublicadoError: si la URL responde 404.
        CapaFallidaError: si la descarga falla por cualquier otra causa.
    """
    try:
        respuesta = httpx2.get(url, timeout=TIEMPO_LIMITE_ESQUEMA_SEGUNDOS, follow_redirects=True)
        if respuesta.status_code == HTTP_NO_ENCONTRADO:
            raise EsquemaNoPublicadoError(f"El esquema {url} no está publicado")
        respuesta.raise_for_status()
        return respuesta.json()
    except (httpx2.HTTPError, ValueError) as error:
        raise CapaFallidaError(f"No se pudo leer el esquema {url}: {error}") from error
