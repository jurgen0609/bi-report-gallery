"""Comprueba que el modelo de un reporte contiene, sin cambios, las tablas compartidas de su base.

Entradas  : ``reportes/<reporte>/modelo/conformidad.json`` (reporte base, tablas compartidas y
            columnas que el reporte agrega) y el TMDL de los PBIP de los dos reportes.
Salidas   : la lista de diferencias, una por línea; vacía si el modelo es conforme. Solo lectura.
Ejecución : ``python -m herramientas.conformidad_modelos --reporte comercial-banca``; sale con 0
            si es conforme y con 1 si hay diferencias. La llama la capa ``reporte`` del gate.
"""

import argparse
import json
import logging
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

from herramientas.cuadre_modelo import buscar_definicion

RAIZ = Path(__file__).resolve().parents[1]
CODIGO_SALIDA_DIFERENCIAS = 1
SANGRIA_ELEMENTO = "\t"
SANGRIA_PROPIEDAD = "\t\t"
SANGRIA_EXPRESION = "\t\t\t"
PATRON_PARQUET = re.compile(r"[\w\-]+\.parquet")
PATRON_NOMBRE_ENTRE_COMILLAS = re.compile(r"^(?P<nombre>'(?:[^']|'')*')(?P<cola>.*)$")
# Las medidas de color salen de los tokens de la marca de cada reporte: no se comparan.
PREFIJO_MEDIDA_COLOR = "CO "
# Propiedades de una columna que el modelo derivado no puede cambiar.
PROPIEDADES_COLUMNA = ("dataType", "formatString", "sortByColumn", "summarizeBy", "isHidden")

logger = logging.getLogger(__name__)


class Medida(NamedTuple):
    """Medida con lo que cuenta para la conformidad.

    Attributes:
        expresion: expresión DAX con los espacios normalizados.
        formato: ``formatString``; None si no lo declara.
    """

    expresion: str
    formato: str | None


class Tabla(NamedTuple):
    """Tabla del modelo con lo que cuenta para la conformidad.

    Attributes:
        parquets: archivos Parquet que lee su partición, en orden alfabético.
        columnas: propiedades de cada columna, por nombre.
        medidas: medidas que aloja, por nombre.
    """

    parquets: tuple[str, ...]
    columnas: dict[str, dict[str, str | None]]
    medidas: dict[str, Medida]


class Modelo(NamedTuple):
    """Modelo semántico leído de su TMDL.

    Attributes:
        tablas: cada tabla por nombre.
        relaciones: pares ``Tabla.Columna`` de origen y destino de cada relación.
    """

    tablas: dict[str, Tabla]
    relaciones: frozenset[tuple[str, str]]


class ConformidadInvalidaError(Exception):
    """El modelo no es conforme o falta su declaración: lleva la causa y el detalle por línea."""

    def __init__(self, detalle: str, salida: str = "") -> None:
        """Guarda la causa y el detalle.

        Args:
            detalle: causa en una línea.
            salida: una línea por diferencia, si hay.
        """
        super().__init__(detalle)
        self.detalle = detalle
        self.salida = salida


def quitar_comillas(nombre: str) -> str:
    """Quita las comillas simples con que TMDL escribe un nombre con espacios.

    Args:
        nombre: nombre tal como aparece en el TMDL.

    Returns:
        El nombre sin comillas.
    """
    return nombre.strip().replace("''", "\0").replace("'", "").replace("\0", "'")


def separar_nombre_y_expresion(resto: str) -> tuple[str, str]:
    """Separa el nombre de un elemento de la expresión que le sigue tras un ``=``.

    Args:
        resto: texto de la cabecera del elemento, sin su palabra clave.

    Returns:
        El nombre sin comillas y el texto de la expresión de esa línea; vacío si no hay.
    """
    resto = resto.strip()
    entre_comillas = PATRON_NOMBRE_ENTRE_COMILLAS.match(resto)
    if entre_comillas:
        nombre, cola = entre_comillas.group("nombre"), entre_comillas.group("cola")
    else:
        nombre, _, cola = resto.partition("=")
        nombre = nombre.strip()
    return quitar_comillas(nombre), cola.strip().removeprefix("=").strip()


def dividir_en_elementos(lineas: Sequence[str]) -> list[list[str]]:
    """Agrupa las líneas de una tabla en un bloque por elemento de primer nivel.

    Args:
        lineas: líneas del archivo de la tabla.

    Returns:
        Cada bloque empieza en la cabecera del elemento (columna, medida, partición) y trae
        sus líneas de propiedades y expresión; las líneas ``///`` no abren bloque.
    """
    bloques: list[list[str]] = []
    for linea in lineas:
        es_elemento = linea.startswith(SANGRIA_ELEMENTO) and not linea.startswith(
            SANGRIA_PROPIEDAD
        )
        if es_elemento and not linea.strip().startswith("///"):
            bloques.append([linea.strip()])
        elif bloques and linea.startswith(SANGRIA_PROPIEDAD):
            bloques[-1].append(linea)
    return bloques


def leer_propiedades(cuerpo: Sequence[str]) -> dict[str, str | None]:
    """Lee las propiedades de un elemento: las líneas con dos tabuladores de sangría.

    Args:
        cuerpo: líneas del bloque sin su cabecera.

    Returns:
        Cada propiedad por su nombre; una propiedad sin valor (``isHidden``) queda en ``"true"``.
    """
    propiedades: dict[str, str | None] = {}
    for linea in cuerpo:
        if not linea.startswith(SANGRIA_PROPIEDAD) or linea.startswith(SANGRIA_EXPRESION):
            continue
        clave, separador, valor = linea.strip().partition(":")
        propiedades[clave.strip()] = valor.strip() if separador else "true"
    return propiedades


def normalizar_expresion(expresion: str) -> str:
    """Deja una expresión con un solo espacio entre palabras.

    Args:
        expresion: texto con saltos de línea y sangrías.

    Returns:
        La expresión en una línea.
    """
    return " ".join(expresion.split())


def leer_tabla(texto: str) -> tuple[str, Tabla]:
    """Lee un archivo ``tables/<Tabla>.tmdl``.

    Args:
        texto: contenido del archivo.

    Returns:
        El nombre de la tabla y su contenido.

    Raises:
        ConformidadInvalidaError: si el archivo no declara una tabla.
    """
    lineas = texto.splitlines()
    cabecera = next((linea for linea in lineas if linea.startswith("table ")), None)
    if cabecera is None:
        raise ConformidadInvalidaError("Archivo de tabla sin la línea table")
    nombre_tabla = separar_nombre_y_expresion(cabecera.removeprefix("table "))[0]
    parquets: set[str] = set()
    columnas: dict[str, dict[str, str | None]] = {}
    medidas: dict[str, Medida] = {}
    for bloque in dividir_en_elementos(lineas):
        palabra, _, resto = bloque[0].partition(" ")
        cuerpo = bloque[1:]
        if palabra == "partition":
            parquets.update(PATRON_PARQUET.findall("\n".join(cuerpo)))
            continue
        if palabra not in {"column", "measure"}:
            continue
        nombre, inicio = separar_nombre_y_expresion(resto)
        propiedades = leer_propiedades(cuerpo)
        if palabra == "column":
            columnas[nombre] = {clave: propiedades.get(clave) for clave in PROPIEDADES_COLUMNA}
            continue
        continuacion = [linea for linea in cuerpo if linea.startswith(SANGRIA_EXPRESION)]
        expresion = normalizar_expresion(" ".join([inicio, *continuacion]))
        medidas[nombre] = Medida(expresion, propiedades.get("formatString"))
    return nombre_tabla, Tabla(tuple(sorted(parquets)), columnas, medidas)


def leer_relaciones(texto: str) -> frozenset[tuple[str, str]]:
    """Lee ``relationships.tmdl``.

    Args:
        texto: contenido del archivo.

    Returns:
        Un par ``Tabla.Columna`` de origen y de destino por relación.
    """
    relaciones = set()
    origen = None
    for linea in texto.splitlines():
        clave, _, valor = linea.strip().partition(":")
        if clave == "fromColumn":
            origen = quitar_comillas(valor)
        elif clave == "toColumn" and origen is not None:
            relaciones.add((origen, quitar_comillas(valor)))
            origen = None
    return frozenset(relaciones)


def leer_modelo(definicion: Path) -> Modelo:
    """Lee las tablas y las relaciones de la carpeta ``definition`` de un modelo.

    Args:
        definicion: carpeta ``definition`` del modelo semántico.

    Returns:
        El modelo leído.
    """
    tablas = dict(
        leer_tabla(ruta.read_text(encoding="utf-8"))
        for ruta in sorted((definicion / "tables").glob("*.tmdl"))
    )
    archivo = definicion / "relationships.tmdl"
    relaciones = (
        leer_relaciones(archivo.read_text(encoding="utf-8")) if archivo.is_file() else set()
    )
    return Modelo(tablas, frozenset(relaciones))


def comparar_columnas(
    nombre: str, base: Tabla, derivada: Tabla, agregadas: Sequence[str]
) -> list[str]:
    """Compara las columnas de una tabla compartida.

    Args:
        nombre: nombre de la tabla.
        base: tabla del reporte base.
        derivada: tabla del reporte que contiene a la base.
        agregadas: columnas que el reporte derivado puede sumar.

    Returns:
        Una diferencia por columna ausente, distinta o sin declarar.
    """
    diferencias = []
    for columna, propiedades in base.columnas.items():
        otra = derivada.columnas.get(columna)
        if otra is None:
            diferencias.append(f"{nombre}[{columna}]: falta en el modelo derivado")
            continue
        diferencias += [
            f"{nombre}[{columna}]: {propiedad} distinto ({valor!r} y {otra[propiedad]!r})"
            for propiedad, valor in propiedades.items()
            if otra[propiedad] != valor
        ]
    sobrantes = set(derivada.columnas) - set(base.columnas) - set(agregadas)
    diferencias += [f"{nombre}[{columna}]: columna sin declarar" for columna in sorted(sobrantes)]
    diferencias += [
        f"{nombre}[{columna}]: declarada pero no existe en el modelo derivado"
        for columna in agregadas
        if columna not in derivada.columnas
    ]
    return diferencias


def comparar_tabla(
    nombre: str, base: Modelo, derivado: Modelo, agregadas: Sequence[str]
) -> list[str]:
    """Compara una tabla compartida: su Parquet y sus columnas.

    Args:
        nombre: nombre de la tabla.
        base: modelo del reporte base.
        derivado: modelo del reporte que contiene a la base.
        agregadas: columnas que el derivado puede sumar.

    Returns:
        Las diferencias de la tabla.
    """
    if nombre not in base.tablas or nombre not in derivado.tablas:
        faltante = "base" if nombre not in base.tablas else "derivado"
        return [f"{nombre}: la tabla falta en el modelo {faltante}"]
    tabla_base, tabla_derivada = base.tablas[nombre], derivado.tablas[nombre]
    diferencias = []
    if tabla_base.parquets != tabla_derivada.parquets:
        diferencias.append(
            f"{nombre}: Parquet distinto ({', '.join(tabla_base.parquets)} y "
            f"{', '.join(tabla_derivada.parquets)})"
        )
    return diferencias + comparar_columnas(nombre, tabla_base, tabla_derivada, agregadas)


def reunir_medidas(modelo: Modelo) -> dict[str, Medida]:
    """Junta las medidas de todas las tablas de un modelo.

    Args:
        modelo: el modelo leído.

    Returns:
        Cada medida por su nombre, único en el modelo.
    """
    return {
        nombre: medida
        for tabla in modelo.tablas.values()
        for nombre, medida in tabla.medidas.items()
    }


def comparar_medidas(base: Modelo, derivado: Modelo) -> tuple[list[str], int]:
    """Compara las medidas que los dos modelos llaman igual, salvo las de color.

    Args:
        base: modelo del reporte base.
        derivado: modelo del reporte que contiene a la base.

    Returns:
        Las diferencias de expresión y de formato, y cuántas medidas se compararon.
    """
    medidas_base, medidas_derivado = reunir_medidas(base), reunir_medidas(derivado)
    comunes = sorted(
        nombre
        for nombre in set(medidas_base) & set(medidas_derivado)
        if not nombre.startswith(PREFIJO_MEDIDA_COLOR)
    )
    diferencias = []
    for nombre in comunes:
        if medidas_base[nombre].expresion != medidas_derivado[nombre].expresion:
            diferencias.append(f"Medida '{nombre}': expresión distinta")
        if medidas_base[nombre].formato != medidas_derivado[nombre].formato:
            diferencias.append(
                f"Medida '{nombre}': formatString distinto "
                f"({medidas_base[nombre].formato!r} y {medidas_derivado[nombre].formato!r})"
            )
    return diferencias, len(comunes)


def comprobar_conformidad(
    base: Modelo, derivado: Modelo, tablas: Sequence[str], agrega: Mapping[str, Sequence[str]]
) -> tuple[list[str], int]:
    """Lista lo que el modelo derivado cambia de las tablas compartidas de su base.

    Args:
        base: modelo del reporte base.
        derivado: modelo del reporte que contiene a la base.
        tablas: tablas compartidas.
        agrega: columnas que el derivado suma, por tabla.

    Returns:
        Las diferencias y cuántas medidas se compararon.
    """
    diferencias = [
        diferencia
        for nombre in tablas
        for diferencia in comparar_tabla(nombre, base, derivado, agrega.get(nombre, []))
    ]
    diferencias += [
        f"Relación {origen} a {destino}: falta en el modelo derivado"
        for origen, destino in sorted(base.relaciones - derivado.relaciones)
        if origen.partition(".")[0] in tablas and destino.partition(".")[0] in tablas
    ]
    diferencias_medidas, comparadas = comparar_medidas(base, derivado)
    return diferencias + diferencias_medidas, comparadas


def evaluar_reporte(raiz: Path, carpeta: Path) -> str:
    """Evalúa la conformidad declarada por un reporte.

    Args:
        raiz: raíz del repo.
        carpeta: ``reportes/<reporte>``.

    Returns:
        El detalle: cuántas tablas y medidas se compararon.

    Raises:
        ConformidadInvalidaError: si falta un modelo o hay diferencias.
    """
    declaracion = json.loads((carpeta / "modelo" / "conformidad.json").read_text(encoding="utf-8"))
    base = leer_modelo(buscar_definicion(raiz / "reportes" / declaracion["base"] / "pbip"))
    derivado = leer_modelo(buscar_definicion(carpeta / "pbip"))
    diferencias, medidas = comprobar_conformidad(
        base, derivado, declaracion["tablas"], declaracion.get("agrega", {})
    )
    if diferencias:
        raise ConformidadInvalidaError(
            f"{len(diferencias)} diferencias con {declaracion['base']}", "\n".join(diferencias)
        )
    return f"{len(declaracion['tablas'])} tablas y {medidas} medidas"


def main(argumentos: Sequence[str] | None = None) -> int:
    """Punto de entrada: corre la conformidad de un reporte y la informa.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 si el modelo es conforme, 1 si hay diferencias.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        logger.info("Conforme: %s", evaluar_reporte(RAIZ, RAIZ / "reportes" / opciones.reporte))
    except ConformidadInvalidaError as error:
        logger.error("%s\n%s", error.detalle, error.salida)
        return CODIGO_SALIDA_DIFERENCIAS
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
