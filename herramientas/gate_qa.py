"""Da el veredicto GO o NO-GO del repo, capa por capa.

Entradas  : el repo y lo versionado en git; en local, las rutas ``GATE_LISTA_NEGRA*`` de
            ``.env.example``; ``gitleaks`` en el PATH.
Salidas   : un resultado por capa (ok, falla o no_aplica) y, en local con todas las capas,
            ``docs/qa/gate.md``.
Ejecución : ``.venv/Scripts/python -m herramientas.gate_qa`` corre todo; ``--capa estilo`` corre
            una (repetible); ``--modo ci`` omite lo que solo existe en la máquina del autor.
            Sale con 0 si es GO y con 1 si es NO-GO.
"""

import argparse
import logging
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

from herramientas.componer_tokens import CARPETA_BASE, revisar_derivados
from herramientas.construir_datos import (
    CARPETA_HUELLAS,
    MANIFIESTO_MODELO,
    MANIFIESTO_ORIGEN_MINA,
    listar_carpetas_gold,
    listar_sectores,
)
from herramientas.cuaderno_fabric import copiar_como_python, llama_a_otro
from herramientas.cuadre_modelo import CuadreInvalidoError, evaluar_reporte
from herramientas.entorno import cargar_entorno
from herramientas.lista_negra import buscar_lista_negra, compilar_excepciones
from herramientas.medir_contraste import evaluar_pares, leer_colores, leer_pares
from herramientas.resultado import CapaFallidaError, ultimas_lineas

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_REPORTES = RAIZ / "reportes"
# Tokens base de cada nivel (estratégico, táctico y operativo), de los que parte cada reporte.
CARPETA_NIVELES = RAIZ / "diseno"
RUTA_REPORTE_RELATIVA = "docs/qa/gate.md"
# Las carpetas de reportes/ traen su propio .sqlfluff: T-SQL de Fabric y Spark SQL de Databricks.
CARPETAS_SQL = (
    "transformacion/modelos",
    "transformacion/macros",
    "transformacion/pruebas",
    "generadores/salud/origen",
    "reportes/retencion-salud/sql",
    "reportes/operaciones-mineria/databricks/gold",
    "reportes/operaciones-mineria/qa/gold",
)
MODO_LOCAL = "local"
MODO_CI = "ci"
ESTADO_OK = "ok"
ESTADO_FALLA = "falla"
ESTADO_NO_APLICA = "no_aplica"
ETIQUETAS_ESTADO = {ESTADO_OK: "OK", ESTADO_FALLA: "FALLA", ESTADO_NO_APLICA: "no aplica"}
DOCUMENTOS_OBLIGATORIOS = ("README.md", "LICENSE")
PATRON_ADR = re.compile(r"^docs/adr/\d{4}-[a-z0-9-]+\.md$")
SECCIONES_ADR = ("Contexto", "Decisión", "Alternativas", "Consecuencias")
RUTA_INDICE_ADR = "docs/adr/README.md"
EXTENSION_MARKDOWN = ".md"
# Destino de un enlace o imagen de Markdown, con título opcional entre comillas.
PATRON_ENLACE = re.compile(r"\]\((?P<destino>[^)\s]+)(?:\s+\"[^\"]*\")?\)")
PATRON_CODIGO_EN_LINEA = re.compile(r"`[^`]*`")
# Un destino con esquema (https:, mailto:) sale del repo y no se revisa.
PATRON_ESQUEMA_URL = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
MARCA_BLOQUE_CODIGO = "```"
# Por su código: el propio archivo tampoco puede contenerlos.
CARACTERES_PROHIBIDOS = {chr(0xB7): "punto medio", chr(0x2014): "raya larga"}
CLAVE_LISTA_NEGRA = "GATE_LISTA_NEGRA_RUTA"
CLAVE_EXCEPCIONES = "GATE_LISTA_NEGRA_EXCEPCIONES_RUTA"
CODIGO_SALIDA_NO_GO = 1

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResultadoCapa:
    """Resultado de una capa del gate.

    Attributes:
        capa: nombre de la capa, uno de ``CAPAS``.
        estado: ``ok``, ``falla`` o ``no_aplica``.
        detalle: una línea que resume lo medido o la causa de la falla.
        segundos: duración de la capa.
        salida: las últimas líneas de la herramienta que falló; vacío si no falló.
    """

    capa: str
    estado: str
    detalle: str
    segundos: float = 0.0
    salida: str = ""


@dataclass(frozen=True)
class NoAplica:
    """Respuesta de una capa que no corresponde en este modo o en este tramo.

    Attributes:
        motivo: por qué no aplica.
    """

    motivo: str


type Capa = Callable[[str], str | NoAplica]


# Utilidades de proceso y de git


def exigir(comando: Sequence[str], descripcion: str) -> str:
    """Corre un comando desde la raíz del repo y exige que salga con 0.

    Args:
        comando: programa y argumentos.
        descripcion: nombre del paso, para el detalle de la falla.

    Returns:
        La salida estándar y la de errores, juntas.

    Raises:
        CapaFallidaError: si el comando sale con un código distinto de 0.
    """
    # Los procesos hijos de Python escriben en UTF-8 aunque la consola de Windows sea cp1252.
    entorno = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    proceso = subprocess.run(
        list(comando),
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=entorno,
        check=False,
    )
    salida = f"{proceso.stdout}\n{proceso.stderr}"
    if proceso.returncode != 0:
        raise CapaFallidaError(
            f"{descripcion}: código de salida {proceso.returncode}", ultimas_lineas(salida)
        )
    return salida


def python_modulo(*argumentos: str) -> list[str]:
    """Arma la línea de comandos que corre un módulo con el mismo intérprete del gate.

    Args:
        *argumentos: módulo y sus argumentos.

    Returns:
        El comando.
    """
    return [sys.executable, "-m", *argumentos]


def listar_versionados() -> list[str]:
    """Lista los archivos que el repo versiona o versionaría: en git y nuevos no ignorados.

    Returns:
        Las rutas relativas a la raíz, con ``/``, de los archivos que existen.
    """
    salida = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=RAIZ,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    rutas = sorted({ruta for ruta in salida.split("\0") if ruta})
    return [ruta for ruta in rutas if (RAIZ / ruta).is_file()]


def leer_ruta_entorno(clave: str) -> Path:
    """Lee del entorno la ruta de un archivo que el gate local necesita.

    Args:
        clave: variable con la ruta.

    Returns:
        La ruta.

    Raises:
        CapaFallidaError: si la variable falta o no apunta a un archivo; el mensaje no repite
            la ruta, que es de la máquina.
    """
    valor = os.environ.get(clave)
    if not valor:
        raise CapaFallidaError(f"No se pudo leer {clave}: falta en el entorno y en .env")
    ruta = Path(valor).expanduser()
    if not ruta.is_file():
        raise CapaFallidaError(f"{clave} no apunta a un archivo")
    return ruta


def resumir_pytest(salida: str) -> str:
    """Extrae la línea final de pytest y exige que no haya pruebas saltadas.

    Args:
        salida: salida de ``pytest -q``.

    Returns:
        La línea de resumen, como ``218 passed in 89.70s``.

    Raises:
        CapaFallidaError: si alguna prueba se saltó, porque deja una parte sin verificar.
    """
    resumen = next(
        (linea.strip("= ") for linea in reversed(salida.splitlines()) if " passed" in linea),
        "sin resumen de pytest",
    )
    if "skipped" in resumen:
        raise CapaFallidaError(f"pytest saltó pruebas: {resumen}", ultimas_lineas(salida))
    return resumen


# Revisiones sin procesos


def listar_adr(archivos: Sequence[str]) -> list[str]:
    """Filtra los ADR de una lista de archivos.

    Args:
        archivos: rutas relativas, con ``/``.

    Returns:
        Las rutas de ``docs/adr/NNNN-nombre.md``.
    """
    return [ruta for ruta in archivos if PATRON_ADR.match(ruta)]


def buscar_caracteres_prohibidos(raiz: Path, archivos: Sequence[str]) -> list[str]:
    """Busca el punto medio y la raya larga en los archivos de texto.

    Args:
        raiz: raíz del repo.
        archivos: rutas relativas a la raíz.

    Returns:
        Un problema por línea, como ``README.md:12: raya larga``.
    """
    problemas = []
    for ruta in archivos:
        try:
            texto = (raiz / ruta).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # Un archivo que no es UTF-8 es binario para esta revisión.
            continue
        for numero, linea in enumerate(texto.splitlines(), start=1):
            nombres = [
                nombre for caracter, nombre in CARACTERES_PROHIBIDOS.items() if caracter in linea
            ]
            problemas.extend(f"{ruta}:{numero}: {nombre}" for nombre in nombres)
    return problemas


def revisar_indice_adr(raiz: Path, archivos: Sequence[str]) -> list[str]:
    """Revisa que el índice de ADR exista y nombre cada ADR versionado.

    Args:
        raiz: raíz del repo.
        archivos: rutas relativas a la raíz, con ``/``.

    Returns:
        Los problemas encontrados; vacío si no hay ADR o si el índice los nombra a todos.
    """
    adrs = listar_adr(archivos)
    if not adrs:
        return []
    if RUTA_INDICE_ADR not in archivos:
        return [f"Falta {RUTA_INDICE_ADR}"]
    indice = (raiz / RUTA_INDICE_ADR).read_text(encoding="utf-8")
    nombres = [PurePosixPath(ruta).name for ruta in adrs]
    return [f"{RUTA_INDICE_ADR}: falta {nombre}" for nombre in nombres if nombre not in indice]


def resolver_enlace(origen: str, destino: str) -> str | None:
    """Resuelve el destino relativo de un enlace a una ruta desde la raíz del repo.

    Args:
        origen: ruta del documento que tiene el enlace, relativa a la raíz.
        destino: destino del enlace, sin ancla ni consulta y ya decodificado.

    Returns:
        La ruta normalizada, o ``None`` si sale del repo.
    """
    if destino.startswith("/"):
        ruta = posixpath.normpath(destino.lstrip("/"))
    else:
        ruta = posixpath.normpath(posixpath.join(posixpath.dirname(origen), destino))
    if ruta == ".." or ruta.startswith("../"):
        return None
    return ruta


def listar_destinos(texto: str) -> list[tuple[int, str]]:
    """Lista los destinos relativos de los enlaces e imágenes de un Markdown.

    Args:
        texto: el Markdown.

    Returns:
        Cada destino con su número de línea, sin ancla ni consulta; fuera quedan los bloques y
        fragmentos de código, las URL con esquema y las anclas de la misma página.
    """
    destinos = []
    en_bloque = False
    for numero, linea in enumerate(texto.splitlines(), start=1):
        if linea.lstrip().startswith(MARCA_BLOQUE_CODIGO):
            en_bloque = not en_bloque
            continue
        if en_bloque:
            continue
        for enlace in PATRON_ENLACE.finditer(PATRON_CODIGO_EN_LINEA.sub("", linea)):
            destino = re.split(r"[#?]", enlace["destino"], maxsplit=1)[0]
            if destino and not PATRON_ESQUEMA_URL.match(destino):
                destinos.append((numero, destino))
    return destinos


def buscar_enlaces_rotos(raiz: Path, archivos: Sequence[str]) -> list[str]:
    """Busca enlaces relativos de los Markdown versionados que no llegan a nada versionado.

    Args:
        raiz: raíz del repo.
        archivos: rutas relativas a la raíz, con ``/``.

    Returns:
        Un problema por enlace roto, como ``README.md:12: enlace roto docs/falta.md``.
    """
    versionados = set(archivos)
    carpetas = {str(carpeta) for ruta in archivos for carpeta in PurePosixPath(ruta).parents}
    problemas = []
    for ruta in archivos:
        if not ruta.endswith(EXTENSION_MARKDOWN):
            continue
        texto = (raiz / ruta).read_text(encoding="utf-8")
        for numero, destino in listar_destinos(texto):
            resuelta = resolver_enlace(ruta, unquote(destino))
            if resuelta is None or (resuelta not in versionados and resuelta not in carpetas):
                problemas.append(f"{ruta}:{numero}: enlace roto {destino}")
    return problemas


def revisar_documentacion(raiz: Path, archivos: Sequence[str]) -> list[str]:
    """Revisa documentos obligatorios, secciones e índice de ADR, enlaces y caracteres prohibidos.

    Args:
        raiz: raíz del repo.
        archivos: rutas relativas a la raíz, con ``/``.

    Returns:
        Los problemas encontrados; vacío si la documentación está completa.
    """
    presentes = set(archivos)
    problemas = [
        f"Falta {documento}" for documento in DOCUMENTOS_OBLIGATORIOS if documento not in presentes
    ]
    for ruta in listar_adr(archivos):
        texto = (raiz / ruta).read_text(encoding="utf-8")
        faltantes = [
            seccion
            for seccion in SECCIONES_ADR
            if not re.search(rf"^## {re.escape(seccion)}\s*$", texto, re.MULTILINE)
        ]
        if faltantes:
            problemas.append(f"{ruta}: faltan las secciones {', '.join(faltantes)}")
    problemas.extend(revisar_indice_adr(raiz, archivos))
    problemas.extend(buscar_enlaces_rotos(raiz, archivos))
    problemas.extend(buscar_caracteres_prohibidos(raiz, archivos))
    return problemas


def listar_reportes(raiz: Path, patron: str) -> list[Path]:
    """Lista las carpetas de reporte que contienen algo.

    Args:
        raiz: carpeta ``reportes``.
        patron: ruta relativa que el reporte tiene que tener, como ``diseno/tokens.json``.

    Returns:
        Las carpetas ``reportes/<reporte>`` que lo tienen, en orden.
    """
    return sorted(carpeta for carpeta in raiz.glob("*") if any(carpeta.glob(patron)))


# Capas


def capa_estilo(_modo: str) -> str:
    """Corre ruff y sqlfluff con la configuración pública del repo.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El detalle.

    Raises:
        CapaFallidaError: si un linter tiene hallazgos o sqlfluff se salta un archivo.
    """
    exigir(python_modulo("ruff", "check", "."), "ruff check")
    exigir(python_modulo("ruff", "format", "--check", "."), "ruff format")
    revisar_cuadernos_con_run()
    carpetas = [carpeta for carpeta in CARPETAS_SQL if (RAIZ / carpeta).is_dir()]
    salida = exigir(python_modulo("sqlfluff", "lint", *carpetas), "sqlfluff")
    # Un archivo saltado deja «All Finished!» sin haberlo revisado.
    if "skipping" in salida.casefold():
        raise CapaFallidaError("sqlfluff se saltó archivos", ultimas_lineas(salida))
    return "ruff check, ruff format y sqlfluff sin hallazgos"


def revisar_cuadernos_con_run() -> None:
    """Corre ruff sobre la copia legible de los cuadernos que ``ruff.toml`` excluye.

    Raises:
        CapaFallidaError: si ruff tiene hallazgos en alguno.
    """
    cuadernos = [ruta for ruta in listar_versionados() if llama_a_otro(RAIZ / ruta)]
    if not cuadernos:
        return
    with tempfile.TemporaryDirectory() as temporal:
        copias = copiar_como_python(RAIZ, cuadernos, Path(temporal))
        exigir(python_modulo("ruff", "check", *copias), "ruff check de los cuadernos")
        exigir(python_modulo("ruff", "format", "--check", *copias), "ruff format de los cuadernos")


def correr_pytest(carpeta: str) -> str:
    """Corre una carpeta de pruebas y exige que no se salte ninguna.

    Args:
        carpeta: ruta de las pruebas.

    Returns:
        El resumen de pytest.
    """
    comando = python_modulo("pytest", "-q", "-p", "no:cacheprovider", carpeta)
    return resumir_pytest(exigir(comando, f"pytest de {carpeta}"))


def capa_unitarias(_modo: str) -> str:
    """Corre las pruebas unitarias.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El resumen de pytest.
    """
    return correr_pytest("pruebas/unitarias")


def leer_reproducibles(raiz: Path) -> dict[str, bytes]:
    """Lee los archivos versionados que una reconstrucción tiene que dejar iguales.

    Args:
        raiz: raíz del repo.

    Returns:
        El contenido de cada manifiesto y cada huella, por ruta y con los saltos de línea
        normalizados; vacío si el archivo todavía no existe.
    """
    rutas = [f"generadores/{sector}/manifiesto.json" for sector in listar_sectores(raiz)]
    rutas += [f"{CARPETA_HUELLAS}/{carpeta}.json" for carpeta in listar_carpetas_gold(raiz)]
    rutas += [MANIFIESTO_MODELO, MANIFIESTO_ORIGEN_MINA]
    contenidos = {}
    for relativa in rutas:
        ruta = raiz / relativa
        contenido = ruta.read_bytes() if ruta.is_file() else b""
        contenidos[relativa] = contenido.replace(b"\r\n", b"\n")
    return contenidos


def capa_datos(_modo: str) -> str:
    """Reconstruye datos y gold, exige iguales manifiestos y huellas y corre la integración.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El detalle.

    Raises:
        CapaFallidaError: si falla la construcción o un manifiesto o una huella cambia.
    """
    antes = leer_reproducibles(RAIZ)
    exigir(python_modulo("herramientas.construir_datos"), "construir_datos")
    despues = leer_reproducibles(RAIZ)
    cambiados = sorted(ruta for ruta, texto in despues.items() if antes[ruta] != texto)
    if cambiados:
        raise CapaFallidaError(f"Archivos que no se reproducen: {', '.join(cambiados)}")
    resumen = correr_pytest("pruebas/integracion")
    return f"{len(antes)} manifiestos y huellas reproducidos y dbt build en verde; {resumen}"


def revisar_contraste(ruta_tokens: Path, nombre: str) -> list[str]:
    """Mide el contraste de cada par que declaran unos tokens.

    Args:
        ruta_tokens: el ``tokens.json``.
        nombre: nivel o reporte, para nombrar el problema.

    Returns:
        Un problema por par bajo su mínimo.
    """
    resultados = evaluar_pares(leer_colores(ruta_tokens), leer_pares(ruta_tokens))
    return [
        f"{nombre}: {r.rol_frente} sobre {r.rol_fondo} da {r.razon:.2f} y pide {r.minimo}"
        for r in resultados
        if not r.cumple
    ]


def listar_niveles() -> list[Path]:
    """Lista los niveles del design system que tienen tokens.

    Returns:
        Las carpetas ``diseno/<nivel>``, sin la base, que es una capa.
    """
    return [
        carpeta
        for carpeta in listar_reportes(CARPETA_NIVELES, "tokens.json")
        if carpeta.name != CARPETA_BASE
    ]


def exigir_diseno(problemas: Sequence[str]) -> None:
    """Falla la capa si hay problemas de diseño.

    Args:
        problemas: uno por línea.

    Raises:
        CapaFallidaError: si la lista no está vacía.
    """
    if problemas:
        raise CapaFallidaError(
            f"{len(problemas)} problemas de diseño", ultimas_lineas("\n".join(problemas))
        )


def capa_diseno(_modo: str) -> str | NoAplica:
    """Mide el contraste de cada nivel y reporte y exige al día los tokens compuestos.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El detalle, o no aplica si no hay tokens de nivel ni de reporte.

    Raises:
        CapaFallidaError: si hay problemas de diseño.
    """
    niveles = listar_niveles()
    reportes = listar_reportes(CARPETA_REPORTES, "diseno/tokens.json")
    if not niveles and not reportes:
        return NoAplica("No hay design system todavía")
    rutas = [(carpeta / "tokens.json", carpeta.name) for carpeta in niveles]
    rutas += [(carpeta / "diseno" / "tokens.json", carpeta.name) for carpeta in reportes]
    problemas = [
        problema for ruta, nombre in rutas for problema in revisar_contraste(ruta, nombre)
    ]
    exigir_diseno(problemas + revisar_derivados(RAIZ))
    return f"Contraste AA en {len(niveles)} niveles y {len(reportes)} reportes, con tokens al día"


def cuadrar_reportes(
    carpetas: Sequence[Path], leer_huella: Callable[[Path], str] | None = None
) -> str:
    """Evalúa la evidencia del cuadre de cada reporte.

    Args:
        carpetas: las carpetas ``reportes/<reporte>``.
        leer_huella: calcula la huella del modelo de un reporte; None si no hay modelo que exigir.

    Returns:
        El detalle de cada reporte.

    Raises:
        CapaFallidaError: si a un reporte le falta la evidencia, quedó vieja o no cuadra.
    """
    detalles = []
    for carpeta in carpetas:
        try:
            huella = leer_huella(carpeta) if leer_huella else None
            detalles.append(f"{carpeta.name}: {evaluar_reporte(RAIZ, carpeta, huella)}")
        except CuadreInvalidoError as error:
            raise CapaFallidaError(f"{carpeta.name}: {error.detalle}", error.salida) from error
    return "; ".join(detalles)


def capa_cuadre_modelo(_modo: str) -> str | NoAplica:
    """Revisa la evidencia del cuadre de cada reporte contra sus cifras de control.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El detalle, o no aplica si ningún reporte declara cifras.

    Raises:
        CapaFallidaError: si a un reporte le falta la evidencia o no cuadra.
    """
    reportes = listar_reportes(CARPETA_REPORTES, "qa/cuadre.json")
    if not reportes:
        return NoAplica("No hay cifras de control en reportes/")
    return cuadrar_reportes(reportes)


def capa_seguridad(modo: str) -> str:
    """Busca secretos y, en local, los términos de la lista negra.

    Args:
        modo: local suma la lista negra, que vive fuera del repo.

    Returns:
        El detalle.

    Raises:
        CapaFallidaError: si falta gitleaks, encuentra algo o hay coincidencias de la lista negra.
    """
    ejecutable = shutil.which("gitleaks")
    if ejecutable is None:
        raise CapaFallidaError("Falta gitleaks en el PATH")
    exigir([ejecutable, "git", "--no-banner", "--redact", "--exit-code", "1", "."], "gitleaks")
    detalle = "gitleaks sin hallazgos en la historia"
    if modo == MODO_CI:
        return detalle
    terminos = leer_ruta_entorno(CLAVE_LISTA_NEGRA).read_text(encoding="utf-8").splitlines()
    excepciones = []
    if os.environ.get(CLAVE_EXCEPCIONES):
        lineas = leer_ruta_entorno(CLAVE_EXCEPCIONES).read_text(encoding="utf-8").splitlines()
        excepciones = compilar_excepciones(lineas)
    coincidencias = buscar_lista_negra(terminos, RAIZ, listar_versionados(), excepciones)
    if coincidencias:
        raise CapaFallidaError(
            f"{len(coincidencias)} coincidencias de la lista negra", "\n".join(coincidencias)
        )
    return f"{detalle}; lista negra sin coincidencias"


def capa_documentacion(_modo: str) -> str:
    """Revisa documentos obligatorios, ADR, enlaces y caracteres prohibidos en lo versionado.

    Args:
        _modo: local o ci; la capa es igual en los dos.

    Returns:
        El detalle.

    Raises:
        CapaFallidaError: si hay problemas, con la lista en la salida.
    """
    archivos = listar_versionados()
    problemas = revisar_documentacion(RAIZ, archivos)
    if problemas:
        raise CapaFallidaError(
            f"{len(problemas)} problemas de documentación", ultimas_lineas("\n".join(problemas))
        )
    return (
        f"{len(listar_adr(archivos))} ADR con sus 4 secciones y en el índice, documentos "
        f"obligatorios presentes, enlaces relativos resueltos, sin punto medio ni raya larga en "
        f"{len(archivos)} archivos"
    )


FUNCIONES_CAPA: dict[str, Capa] = {
    "estilo": capa_estilo,
    "unitarias": capa_unitarias,
    "datos": capa_datos,
    "diseno": capa_diseno,
    "cuadre_modelo": capa_cuadre_modelo,
    "seguridad": capa_seguridad,
    "documentacion": capa_documentacion,
}
CAPAS = tuple(FUNCIONES_CAPA)


# Ejecución y reporte


def ejecutar_capa(capa: str, funcion: Capa, modo: str) -> ResultadoCapa:
    """Corre una capa y traduce su respuesta o su falla a un resultado.

    Args:
        capa: nombre de la capa.
        funcion: la que la corre.
        modo: local o ci.

    Returns:
        El resultado, con su duración.
    """
    logger.info("Capa %s: inicio", capa)
    inicio = time.monotonic()
    estado, salida = ESTADO_OK, ""
    try:
        respuesta = funcion(modo)
        if isinstance(respuesta, NoAplica):
            estado, detalle = ESTADO_NO_APLICA, respuesta.motivo
        else:
            detalle = respuesta
    except CapaFallidaError as falla:
        estado, detalle, salida = ESTADO_FALLA, falla.detalle, falla.salida
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        estado, detalle = ESTADO_FALLA, f"No se pudo correr la capa: {error}"
    resultado = ResultadoCapa(capa, estado, detalle, round(time.monotonic() - inicio, 1), salida)
    logger.info("Capa %s: %s en %.0f s, %s", capa, estado, resultado.segundos, detalle)
    # En el CI no se escribe el reporte: sin esta línea, la causa de la falla no queda en el log.
    if salida:
        logger.error("Capa %s: salida de la herramienta\n%s", capa, salida)
    return resultado


def es_go(resultados: Sequence[ResultadoCapa]) -> bool:
    """Decide el veredicto: GO si ninguna capa falla; no_aplica no bloquea.

    Args:
        resultados: resultados consolidados.

    Returns:
        True si es GO.
    """
    return bool(resultados) and all(r.estado != ESTADO_FALLA for r in resultados)


def describir_version() -> str:
    """Describe el commit evaluado y si el árbol tiene cambios fuera del reporte del gate.

    Returns:
        Un texto como ``commit abc1234, árbol limpio``.
    """
    commit = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    cambios = subprocess.run(
        ["git", "status", "--porcelain", "--", ".", f":(exclude){RUTA_REPORTE_RELATIVA}"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    estado_arbol = "con cambios sin commit" if cambios else "árbol limpio"
    return f"commit {commit or 'desconocido'}, {estado_arbol}"


def armar_reporte(resultados: Sequence[ResultadoCapa], modo: str, version: str) -> str:
    """Arma el reporte del gate en Markdown.

    Args:
        resultados: resultados consolidados.
        modo: local o ci.
        version: commit evaluado, de ``describir_version``.

    Returns:
        El reporte.
    """
    veredicto = "GO" if es_go(resultados) else "NO-GO"
    momento = datetime.now(UTC).strftime("%Y-%m-%d %H:%M")
    lineas = [
        f"# Gate QA: {veredicto}",
        "",
        f"Modo {modo}, {version}, {momento} UTC.",
        "",
        "| Capa | Estado | Detalle | Segundos |",
        "|---|---|---|---:|",
    ]
    for resultado in resultados:
        detalle = resultado.detalle.replace("|", "\\|")
        etiqueta = ETIQUETAS_ESTADO[resultado.estado]
        lineas.append(f"| {resultado.capa} | {etiqueta} | {detalle} | {resultado.segundos:.0f} |")
    con_salida = [r for r in resultados if r.estado == ESTADO_FALLA and r.salida]
    if con_salida:
        lineas += ["", "## Salida de las capas con falla"]
    for resultado in con_salida:
        lineas += ["", f"### {resultado.capa}", "", "```text", resultado.salida, "```"]
    return "\n".join(lineas) + "\n"


def main(
    argumentos: list[str] | None = None, funciones: Mapping[str, Capa] = FUNCIONES_CAPA
) -> int:
    """Punto de entrada: corre las capas y devuelve el código del veredicto.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.
        funciones: las capas, por nombre y en el orden en que corren.

    Returns:
        0 si es GO, 1 si es NO-GO.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--capa", action="append", choices=tuple(funciones), help="capa a correr; repetible"
    )
    parser.add_argument("--modo", choices=(MODO_LOCAL, MODO_CI), default=MODO_LOCAL)
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cargar_entorno(RAIZ / ".env")
    resultados = [
        ejecutar_capa(capa, funciones[capa], opciones.modo) for capa in opciones.capa or funciones
    ]
    if opciones.modo == MODO_LOCAL and opciones.capa is None:
        ruta = RAIZ / RUTA_REPORTE_RELATIVA
        ruta.parent.mkdir(parents=True, exist_ok=True)
        texto = armar_reporte(resultados, opciones.modo, describir_version())
        ruta.write_text(texto, encoding="utf-8", newline="")
        logger.info("Reporte en %s", RUTA_REPORTE_RELATIVA)
    veredicto_go = es_go(resultados)
    logger.info("Veredicto: %s", "GO" if veredicto_go else "NO-GO")
    return 0 if veredicto_go else CODIGO_SALIDA_NO_GO


if __name__ == "__main__":
    raise SystemExit(main())
