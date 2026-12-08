"""Extrae del gold las cifras del prototipo HTML de un reporte y las cuadra con su manifiesto.

Entradas  : las vistas de dbt en ``datos/galeria.duckdb``, las consultas
            ``reportes/<reporte>/diseno/prototipo/consultas/*.sql`` y ``prototipo/cuadre.json``,
            que nombra el manifiesto del generador y dónde se lee cada cifra de control.
Salidas   : ``reportes/<reporte>/diseno/prototipo/datos.json``, con las filas de cada consulta y el
            cuadre de cada cifra; código de salida 1 si alguna cifra no cuadra.
Ejecución : ``.venv/Scripts/python -m herramientas.extraer_prototipo --reporte finanzas-banca``;
            solo lee la base y reescribe el archivo, así que es reejecutable.
"""

import argparse
import json
import logging
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
RUTA_BASE = Path("datos") / "galeria.duckdb"
CARPETA_REPORTES = Path("reportes")
CARPETA_PROTOTIPO = Path("diseno") / "prototipo"
# Decimales con que se guarda un número en datos.json: más que los 4 del gold, para no redondear
# dos veces una razón, y pocos para que el archivo no dependa del último bit de un double.
DECIMALES_DATOS = 6

logger = logging.getLogger(__name__)


class PunteroInvalidoError(Exception):
    """Un puntero de cuadre.json no apunta a exactamente una fila con la columna pedida."""


def normalizar_valor(valor: Any) -> Any:
    """Convierte un valor de DuckDB en uno de JSON que se escribe siempre igual.

    Args:
        valor: el valor de una celda.

    Returns:
        Un float redondeado para los números con decimales; el valor tal cual en el resto.
    """
    if isinstance(valor, Decimal | float):
        return round(float(valor), DECIMALES_DATOS)
    return valor


def correr_consultas(
    conexion: duckdb.DuckDBPyConnection, carpeta: Path
) -> dict[str, list[dict[str, Any]]]:
    """Corre cada consulta de la carpeta y guarda sus filas con el nombre del archivo.

    Args:
        conexion: la base de dbt, abierta en solo lectura.
        carpeta: carpeta ``consultas`` del prototipo.

    Returns:
        ``{<archivo sin extensión>: [fila, ...]}``, en orden de nombre; una fila es un diccionario.

    Raises:
        FileNotFoundError: si la carpeta no tiene ninguna consulta.
    """
    rutas = sorted(carpeta.glob("*.sql"))
    if not rutas:
        raise FileNotFoundError(f"No hay consultas .sql en {carpeta.as_posix()}")
    consultas = {}
    for ruta in rutas:
        relacion = conexion.sql(ruta.read_text(encoding="utf-8"))
        columnas = relacion.columns
        filas = [
            {
                columna: normalizar_valor(valor)
                for columna, valor in zip(columnas, fila, strict=True)
            }
            for fila in relacion.fetchall()
        ]
        consultas[ruta.stem] = filas
        logger.info("Leídas %d filas de %s", len(filas), ruta.name)
    return consultas


def leer_puntero(consultas: dict[str, list[dict[str, Any]]], puntero: dict[str, Any]) -> Any:
    """Busca el valor al que apunta una entrada de cuadre.json.

    Args:
        consultas: las filas de cada consulta.
        puntero: ``consulta``, ``columna`` y, si hace falta, ``donde`` con las columnas exigidas.

    Returns:
        El valor de la celda.

    Raises:
        PunteroInvalidoError: si la consulta no existe o no hay exactamente una fila que cumpla.
    """
    nombre = puntero["consulta"]
    if nombre not in consultas:
        raise PunteroInvalidoError(f"Consulta inexistente en cuadre.json: {nombre}")
    condiciones = puntero.get("donde", {})
    filas = [
        fila
        for fila in consultas[nombre]
        if all(fila.get(columna) == valor for columna, valor in condiciones.items())
    ]
    if len(filas) != 1 or puntero["columna"] not in filas[0]:
        raise PunteroInvalidoError(
            f"Puntero inválido en {nombre}: {len(filas)} filas con {condiciones} y columna "
            f"{puntero['columna']}"
        )
    return filas[0][puntero["columna"]]


def cuadrar(
    consultas: dict[str, list[dict[str, Any]]],
    punteros: list[dict[str, Any]],
    totales: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compara cada cifra que muestra el prototipo con la del manifiesto, sin tolerancia.

    Args:
        consultas: las filas de cada consulta.
        punteros: las entradas ``cifras`` de cuadre.json, con su clave ``cifra``.
        totales: los ``totales`` del manifiesto, con ``valor`` y ``decimales`` por cifra.

    Returns:
        Una entrada por puntero, con la cifra, el valor esperado, el obtenido y si cuadra.

    Raises:
        PunteroInvalidoError: si un puntero no encuentra su fila o su cifra en el manifiesto.
    """
    resultado = []
    for puntero in punteros:
        cifra = puntero["cifra"]
        if cifra not in totales:
            raise PunteroInvalidoError(f"Cifra inexistente en el manifiesto: {cifra}")
        esperado = Decimal(totales[cifra]["valor"])
        paso = Decimal(1).scaleb(-totales[cifra]["decimales"])
        # El valor del prototipo se redondea a los decimales del manifiesto antes de comparar.
        obtenido = Decimal(str(leer_puntero(consultas, puntero))).quantize(paso, ROUND_HALF_UP)
        resultado.append(
            {
                "cifra": cifra,
                "esperado": str(esperado),
                "obtenido": str(obtenido),
                "cuadra": obtenido == esperado,
            }
        )
    return resultado


def extraer(raiz: Path, reporte: str) -> dict[str, Any]:
    """Arma el contenido de datos.json de un reporte.

    Args:
        raiz: raíz del repo.
        reporte: carpeta del reporte en ``reportes/``.

    Returns:
        ``{"consultas": ..., "cuadre": ..., "origen": ...}``; ``origen`` lleva la ruta y la semilla
        del manifiesto y el valor de cada cifra de control, para el overlay de origen.

    Raises:
        FileNotFoundError: si falta la base de dbt, las consultas o cuadre.json.
        PunteroInvalidoError: si un puntero de cuadre.json no es válido.
    """
    carpeta = raiz / CARPETA_REPORTES / reporte / CARPETA_PROTOTIPO
    ruta_base = raiz / RUTA_BASE
    if not ruta_base.is_file():
        raise FileNotFoundError(f"No existe {RUTA_BASE.as_posix()}: correr construir_datos")
    cuadre = json.loads((carpeta / "cuadre.json").read_text(encoding="utf-8"))
    manifiesto = json.loads((raiz / cuadre["manifiesto"]).read_text(encoding="utf-8"))
    with duckdb.connect(str(ruta_base), read_only=True) as conexion:
        consultas = correr_consultas(conexion, carpeta / "consultas")
    return {
        "consultas": consultas,
        "cuadre": cuadrar(consultas, cuadre["cifras"], manifiesto["totales"]),
        "origen": {
            "manifiesto": cuadre["manifiesto"],
            "semilla": manifiesto["semilla"],
            "totales": {cifra: total["valor"] for cifra, total in manifiesto["totales"].items()},
        },
    }


def escribir_json(ruta: Path, contenido: dict[str, Any]) -> None:
    """Escribe el JSON con sangría, en UTF-8 y con saltos LF.

    Args:
        ruta: el archivo a escribir.
        contenido: el objeto a serializar.
    """
    texto = json.dumps(contenido, ensure_ascii=False, indent=2) + "\n"
    # newline vacío no traduce los saltos: el archivo versionado queda en LF también en Windows.
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        archivo.write(texto)


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: escribe datos.json y devuelve 1 si alguna cifra no cuadra.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 si todas las cifras cuadran, 1 si alguna no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta del reporte en reportes/")
    parser.add_argument("--raiz", type=Path, default=RAIZ, help="raíz del repo")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    contenido = extraer(opciones.raiz, opciones.reporte)
    ruta = opciones.raiz / CARPETA_REPORTES / opciones.reporte / CARPETA_PROTOTIPO / "datos.json"
    escribir_json(ruta, contenido)
    fallas = [entrada for entrada in contenido["cuadre"] if not entrada["cuadra"]]
    for entrada in fallas:
        logger.error(
            "%s no cuadra: esperado %s, obtenido %s",
            entrada["cifra"],
            entrada["esperado"],
            entrada["obtenido"],
        )
    total = len(contenido["cuadre"])
    logger.info("Cuadradas %d de %d cifras con su manifiesto", total - len(fallas), total)
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
