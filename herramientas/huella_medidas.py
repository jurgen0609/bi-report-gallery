"""Guarda la huella de las medidas de cifra de cada reporte y detecta cuando cambian.

Entradas  : las consultas ``reportes/<reporte>/qa/*.dax`` y el TMDL del PBIP.
Salidas   : ``reportes/<reporte>/qa/huella-medidas.json``: un sha256 por cada medida, columna
            calculada y tabla calculada de la que dependen las cifras que piden las consultas.
Ejecución : ``.venv/Scripts/python -m herramientas.huella_medidas`` compara, sin Desktop;
            con ``--registrar`` reescribe la huella, solo cuando un cambio de cifra es a
            propósito. Sale con 0 si coincide y con 1 si no.
"""

import argparse
import hashlib
import json
import logging
import re
import textwrap
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from herramientas.cuadre_modelo import buscar_definicion

RAIZ = Path(__file__).resolve().parents[1]
RUTA_HUELLA = "qa/huella-medidas.json"
# El rediseño cambia los titulares, el HTML y los colores (no las cifras): se recorren sus
# dependencias, pero su texto no entra en la huella. Los titulares los cuadra cuadre_modelo.
PATRON_PRESENTACION = re.compile(r"Titular|^HTML |^CO ")
PATRON_TABLA = re.compile(r"^table (?P<nombre>'(?:[^']|'')+'|\S+)")
PATRON_OBJETO = re.compile(
    r"^\t(?P<tipo>measure|column|partition) (?P<nombre>'(?:[^']|'')+'|[^\s=]+)\s*=\s*"
    r"(?P<expresion>.*)$"
)
# Un objeto ocupa su línea de declaración y las que siguen con más sangría que sus propiedades.
SANGRIA_EXPRESION = "\t\t\t"
LINEA_ORIGEN_PARTICION = "\t\tsource ="
PATRON_TEXTO_O_COMENTARIO = re.compile(r'"(?:[^"]|"")*"|//[^\n]*|--[^\n]*|/\*.*?\*/', re.DOTALL)
# Referencia ``Tabla[Nombre]``, ``'Tabla con espacios'[Nombre]`` o ``[Nombre]``.
PATRON_REFERENCIA = re.compile(
    r"(?:'(?P<comillas>(?:[^']|'')+)'|(?<![\w\]])(?P<tabla>\w+))?\[(?P<nombre>[^\[\]]+)\]"
)
PATRON_PALABRA = re.compile(r"'(?P<comillas>(?:[^']|'')+)'|(?P<palabra>\w+)")

logger = logging.getLogger(__name__)


class Clave(NamedTuple):
    """Identifica un objeto DAX del modelo.

    Attributes:
        tipo: ``medida``, ``columna`` o ``tabla``.
        tabla: tabla que lo contiene; vacío en una medida, cuyo nombre es único en el modelo.
        nombre: su nombre; vacío en una tabla calculada.
    """

    tipo: str
    tabla: str
    nombre: str

    def __str__(self) -> str:
        """Escribe la clave como aparece en la huella."""
        if self.tipo == "medida":
            return f"medida {self.nombre}"
        if self.tipo == "tabla":
            return f"tabla {self.tabla}"
        return f"columna {self.tabla}[{self.nombre}]"


@dataclass(frozen=True)
class Modelo:
    """Objetos DAX de un modelo semántico.

    Attributes:
        objetos: la expresión de cada medida, columna calculada y tabla calculada.
        duenas: la tabla donde está declarado cada objeto.
    """

    objetos: dict[Clave, str]
    duenas: dict[Clave, str]


class HuellaInvalidaError(Exception):
    """La huella no coincide: lleva la causa en una línea y los objetos que cambiaron."""

    def __init__(self, detalle: str, salida: str = "") -> None:
        """Guarda la causa y el detalle.

        Args:
            detalle: causa en una línea.
            salida: una línea por objeto que cambió, apareció o desapareció.
        """
        super().__init__(detalle)
        self.detalle = detalle
        self.salida = salida


def quitar_comillas(nombre: str) -> str:
    """Devuelve el nombre de un objeto TMDL sin las comillas simples que lo encierran.

    Args:
        nombre: como aparece en el archivo.

    Returns:
        El nombre real.
    """
    if nombre.startswith("'"):
        return nombre[1:-1].replace("''", "'")
    return nombre


def normalizar_expresion(lineas: list[str]) -> str:
    """Quita la sangría y los espacios sobrantes: reordenar el archivo no cambia la huella.

    Args:
        lineas: líneas de la expresión, con la sangría del TMDL.

    Returns:
        La expresión.
    """
    primera, *resto = lineas
    cuerpo = textwrap.dedent("\n".join(linea.rstrip() for linea in resto))
    return f"{primera.strip()}\n{cuerpo}".strip()


def recorrer_bloques(lineas: list[str]) -> Iterator[tuple[re.Match[str], list[str]]]:
    """Recorre las declaraciones de medidas, columnas calculadas y particiones de un TMDL.

    Args:
        lineas: el archivo de una tabla.

    Yields:
        La declaración y las líneas que le siguen con más sangría o en blanco.
    """
    for indice, linea in enumerate(lineas):
        if not (declaracion := PATRON_OBJETO.match(linea)):
            continue
        bloque = []
        for siguiente in lineas[indice + 1 :]:
            if siguiente.strip() and not siguiente.startswith("\t\t"):
                break
            bloque.append(siguiente)
        yield declaracion, bloque


def leer_expresion(inicio: str, bloque: list[str]) -> str:
    """Junta la expresión de un objeto: lo que sigue a ``=`` y sus líneas de continuación.

    Args:
        inicio: el texto después de ``=`` en la declaración.
        bloque: las líneas que siguen.

    Returns:
        La expresión normalizada.
    """
    lineas = [inicio]
    for linea in bloque:
        # Las propiedades tienen menos sangría que la expresión y la cierran.
        if linea.strip() and not linea.startswith(SANGRIA_EXPRESION):
            break
        lineas.append(linea)
    return normalizar_expresion(lineas)


def leer_modelo(definicion: Path) -> Modelo:
    """Lee las medidas, columnas calculadas y tablas calculadas de un modelo.

    Args:
        definicion: carpeta ``definition`` del modelo semántico.

    Returns:
        El modelo.
    """
    objetos: dict[Clave, str] = {}
    duenas: dict[Clave, str] = {}
    for ruta in sorted((definicion / "tables").glob("*.tmdl")):
        lineas = ruta.read_text(encoding="utf-8-sig").splitlines()
        tabla = next(
            quitar_comillas(coincidencia["nombre"])
            for linea in lineas
            if (coincidencia := PATRON_TABLA.match(linea))
        )
        for declaracion, bloque in recorrer_bloques(lineas):
            nombre = quitar_comillas(declaracion["nombre"])
            if declaracion["tipo"] == "measure":
                clave = Clave("medida", "", nombre)
                expresion = leer_expresion(declaracion["expresion"], bloque)
            elif declaracion["tipo"] == "column":
                clave = Clave("columna", tabla, nombre)
                expresion = leer_expresion(declaracion["expresion"], bloque)
            elif declaracion["expresion"].strip() == "calculated":
                clave = Clave("tabla", tabla, "")
                origen = next(
                    indice
                    for indice, linea in enumerate(bloque)
                    if linea.startswith(LINEA_ORIGEN_PARTICION)
                )
                inicio = bloque[origen].removeprefix(LINEA_ORIGEN_PARTICION)
                expresion = leer_expresion(inicio, bloque[origen + 1 :])
            else:
                continue
            objetos[clave] = expresion
            duenas[clave] = tabla
    return Modelo(objetos, duenas)


def buscar_referencias(modelo: Modelo, dax: str, duena: str) -> set[Clave]:
    """Busca los objetos del modelo que nombra un texto DAX.

    Args:
        modelo: el modelo.
        dax: una expresión o una consulta.
        duena: tabla del objeto que tiene la expresión; vacío para una consulta.

    Returns:
        Las claves que existen en el modelo. Ante la duda se incluye de más.
    """
    limpio = PATRON_TEXTO_O_COMENTARIO.sub(
        lambda hallazgo: '""' if hallazgo[0].startswith('"') else " ", dax
    )
    claves = set()
    for referencia in PATRON_REFERENCIA.finditer(limpio):
        tabla = referencia["comillas"] or referencia["tabla"] or ""
        nombre = referencia["nombre"]
        claves.add(Clave("columna", tabla or duena, nombre))
        claves.add(Clave("medida", "", nombre))
    for hallazgo in PATRON_PALABRA.finditer(re.sub(r"\[[^\]]*\]", " ", limpio)):
        claves.add(Clave("tabla", hallazgo["comillas"] or hallazgo["palabra"], ""))
    return claves & modelo.objetos.keys()


def calcular_dependencias(modelo: Modelo, consultas: list[str]) -> set[Clave]:
    """Sigue las referencias de las consultas hasta que no aparecen objetos nuevos.

    Args:
        modelo: el modelo.
        consultas: el texto DAX de cada consulta del cuadre.

    Returns:
        Las claves de las que dependen las consultas.
    """
    pendientes = set()
    for consulta in consultas:
        pendientes |= buscar_referencias(modelo, consulta, "")
    visitadas: set[Clave] = set()
    while pendientes:
        clave = pendientes.pop()
        visitadas.add(clave)
        nuevas = buscar_referencias(modelo, modelo.objetos[clave], modelo.duenas[clave])
        pendientes |= nuevas - visitadas
    return visitadas


def calcular_huella(carpeta: Path) -> dict[str, list[str] | dict[str, str]]:
    """Calcula la huella de las cifras de un reporte.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        ``excluidas``, las medidas de presentación que las consultas alcanzan, y ``objetos``, el
        sha256 de cada objeto por su nombre.

    Raises:
        HuellaInvalidaError: si el reporte no tiene consultas de cuadre.
    """
    rutas = sorted((carpeta / "qa").glob("*.dax"), key=lambda ruta: ruta.name)
    if not rutas:
        raise HuellaInvalidaError(f"{carpeta.name} no tiene consultas qa/*.dax")
    modelo = leer_modelo(buscar_definicion(carpeta / "pbip"))
    dependencias = calcular_dependencias(
        modelo, [ruta.read_text(encoding="utf-8-sig") for ruta in rutas]
    )
    excluidas = {
        clave
        for clave in dependencias
        if clave.tipo == "medida" and PATRON_PRESENTACION.search(clave.nombre)
    }
    return {
        "excluidas": sorted(clave.nombre for clave in excluidas),
        "objetos": {
            str(clave): hashlib.sha256(modelo.objetos[clave].encode("utf-8")).hexdigest()
            for clave in sorted(dependencias - excluidas, key=str)
        },
    }


def evaluar_huella(carpeta: Path) -> str:
    """Compara la huella registrada de un reporte con la del modelo actual.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        El detalle: cuántos objetos siguen iguales.

    Raises:
        HuellaInvalidaError: si falta la huella o algún objeto cambió, apareció o desapareció.
    """
    ruta = carpeta / RUTA_HUELLA
    if not ruta.is_file():
        raise HuellaInvalidaError(f"Falta {carpeta.name}/{RUTA_HUELLA}")
    registrados = json.loads(ruta.read_text(encoding="utf-8"))["objetos"]
    actuales = calcular_huella(carpeta)["objetos"]
    cambios = [
        f"cambió: {nombre}"
        for nombre in sorted(registrados.keys() & actuales.keys())
        if registrados[nombre] != actuales[nombre]
    ]
    cambios += [f"ya no está: {nombre}" for nombre in sorted(registrados.keys() - actuales.keys())]
    cambios += [f"es nuevo: {nombre}" for nombre in sorted(actuales.keys() - registrados.keys())]
    if cambios:
        raise HuellaInvalidaError(
            f"{len(cambios)} objetos de cifra distintos de la huella registrada",
            "\n".join(cambios),
        )
    return f"{len(actuales)} objetos sin cambios"


def main(argumentos: list[str] | None = None) -> int:
    """Compara o registra la huella de uno o de todos los reportes con modelo.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 si todo coincide o se registró, 1 si no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", help="carpeta dentro de reportes/; por defecto, todas")
    parser.add_argument("--registrar", action="store_true", help="reescribe la huella")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpetas = sorted(
        carpeta
        for carpeta in (RAIZ / "reportes").glob(opciones.reporte or "*")
        if any(carpeta.glob("pbip/*.SemanticModel"))
    )
    if not carpetas:
        logger.error("No hay reportes con modelo que coincidan")
        return 1
    codigo = 0
    for carpeta in carpetas:
        try:
            if opciones.registrar:
                huella = calcular_huella(carpeta)
                texto = json.dumps(huella, ensure_ascii=False, indent=2) + "\n"
                # newline vacío no traduce los saltos: la huella queda en LF también en Windows.
                (carpeta / RUTA_HUELLA).write_text(texto, encoding="utf-8", newline="")
                logger.info("%s: %d objetos registrados", carpeta.name, len(huella["objetos"]))
            else:
                logger.info("%s: %s", carpeta.name, evaluar_huella(carpeta))
        except HuellaInvalidaError as error:
            logger.error("%s: %s\n%s", carpeta.name, error.detalle, error.salida)
            codigo = 1
    return codigo


if __name__ == "__main__":
    raise SystemExit(main())
