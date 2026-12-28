"""Extrae del gold las cifras de referencia de un reporte y las cuadra con su manifiesto.

Entradas  : las vistas de dbt en ``datos/galeria.duckdb``, las consultas
            ``reportes/<reporte>/qa/referencia/consultas/*.sql`` y ``referencia/cuadre.json``,
            que nombra el manifiesto del generador, las secciones de cifras que se cuadran
            (``secciones``; por defecto, ``totales``), otros manifiestos con sus secciones
            (``adicionales``, opcional) y dónde se lee cada cifra de control. Con ``parquet``
            (opcional), las consultas leen los Parquet de esa carpeta, uno por vista, en lugar
            de las vistas de dbt: es el caso de un reporte que se transforma fuera de dbt.
Salidas   : ``reportes/<reporte>/qa/referencia/datos.json``, con las filas de cada consulta y el
            cuadre de cada cifra; código de salida 1 si alguna cifra no cuadra. Con
            ``--por-turno``, solo el archivo que declara ``porTurno``: una fila por turno que no
            es el de referencia y fila de cada consulta pedida.
Ejecución : ``.venv/Scripts/python -m herramientas.extraer_referencia --reporte finanzas-banca``;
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

from herramientas.cuadre_modelo import normalizar_numero

RAIZ = Path(__file__).resolve().parents[1]
RUTA_BASE = Path("datos") / "galeria.duckdb"
CARPETA_REPORTES = Path("reportes")
CARPETA_REFERENCIA = Path("qa") / "referencia"
SECCIONES_POR_DEFECTO = ("totales",)

logger = logging.getLogger(__name__)


class PunteroInvalidoError(Exception):
    """Una entrada de cuadre.json no apunta a una fila con su columna o a una sección única."""


def normalizar_valor(valor: Any) -> Any:
    """Convierte un valor de DuckDB en uno de JSON que se escribe siempre igual.

    Args:
        valor: el valor de una celda.

    Returns:
        Un float redondeado para los números con decimales; el valor tal cual en el resto.
    """
    if isinstance(valor, Decimal | float):
        return normalizar_numero(valor)
    return valor


def correr_consulta(conexion: duckdb.DuckDBPyConnection, ruta: Path) -> list[dict[str, Any]]:
    """Corre una consulta de referencia.

    Args:
        conexion: la base de dbt, abierta en solo lectura.
        ruta: archivo ``.sql``.

    Returns:
        Sus filas, cada una un diccionario con los valores normalizados.
    """
    relacion = conexion.sql(ruta.read_text(encoding="utf-8"))
    columnas = relacion.columns
    return [
        {columna: normalizar_valor(valor) for columna, valor in zip(columnas, fila, strict=True)}
        for fila in relacion.fetchall()
    ]


def correr_consultas(
    conexion: duckdb.DuckDBPyConnection, carpeta: Path
) -> dict[str, list[dict[str, Any]]]:
    """Corre cada consulta de la carpeta y guarda sus filas con el nombre del archivo.

    Args:
        conexion: la base de dbt, abierta en solo lectura.
        carpeta: carpeta ``consultas`` de la referencia.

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
        filas = correr_consulta(conexion, ruta)
        consultas[ruta.stem] = filas
        logger.info("Leídas %d filas de %s", len(filas), ruta.name)
    return consultas


def nombre_original(configuracion: dict[str, Any]) -> str:
    """Nombra la dimensión de turnos con su catálogo, para leerla aunque exista la vista sombra.

    Args:
        configuracion: ``porTurno`` de cuadre.json.

    Returns:
        ``<catalogo>.main.<vista>``.
    """
    return f"{configuracion['catalogo']}.main.{configuracion['vista']}"


def marcar_turno(
    conexion: duckdb.DuckDBPyConnection, configuracion: dict[str, Any], turno: int
) -> None:
    """Hace que un turno sea el de referencia con una vista temporal sobre la dimensión.

    Así las consultas devuelven ese turno sin cambiar su texto.

    Args:
        conexion: la base de dbt, abierta en solo lectura.
        configuracion: ``porTurno`` de cuadre.json.
        turno: el turno que se marca.
    """
    vista, columna, marca = (configuracion[clave] for clave in ("vista", "columna", "marca"))
    # Los identificadores salen de cuadre.json, versionado: SQL no admite enlazarlos. Sin el
    # catálogo en el FROM, la vista se llamaría a sí misma.
    conexion.execute(
        f"CREATE OR REPLACE TEMP VIEW {vista} AS "  # noqa: S608
        f"SELECT * REPLACE ({columna} = {int(turno)} AS {marca}) "
        f"FROM {nombre_original(configuracion)}"
    )


def correr_por_turno(
    conexion: duckdb.DuckDBPyConnection, carpeta: Path, configuracion: dict[str, Any]
) -> dict[str, list[dict[str, Any]]]:
    """Corre las consultas pedidas para cada turno que no es el de referencia.

    Args:
        conexion: la base de dbt, abierta en solo lectura.
        carpeta: carpeta ``consultas`` de la referencia.
        configuracion: ``porTurno`` de cuadre.json: ``vista``, ``catalogo``, ``columna`` (el
            turno), ``marca`` (la columna que señala la referencia) y ``consultas``.

    Returns:
        ``{<consulta>: [fila, ...]}``, con el turno como primera columna de cada fila.
    """
    columna, marca = configuracion["columna"], configuracion["marca"]
    turnos = conexion.execute(
        f"SELECT {columna} FROM {nombre_original(configuracion)} "  # noqa: S608
        f"WHERE NOT {marca} ORDER BY {columna}"
    ).fetchall()
    consultas = {nombre: [] for nombre in configuracion["consultas"]}
    for (turno,) in turnos:
        marcar_turno(conexion, configuracion, turno)
        for nombre, filas in consultas.items():
            filas.extend(
                {columna: turno, **fila}
                for fila in correr_consulta(conexion, carpeta / f"{nombre}.sql")
            )
    logger.info("Leídos %d turnos fuera del de referencia", len(turnos))
    return consultas


def extraer_por_turno(raiz: Path, reporte: str) -> int:
    """Escribe las cifras de los otros turnos donde lo declara cuadre.json.

    Args:
        raiz: raíz del repo.
        reporte: carpeta del reporte en ``reportes/``.

    Returns:
        La cantidad de turnos escritos.

    Raises:
        FileNotFoundError: si falta cuadre.json o la base de dbt.
        KeyError: si cuadre.json no declara ``porTurno``.
    """
    carpeta = raiz / CARPETA_REPORTES / reporte / CARPETA_REFERENCIA
    cuadre = json.loads((carpeta / "cuadre.json").read_text(encoding="utf-8"))
    configuracion = cuadre["porTurno"]
    with abrir_fuente(raiz, cuadre) as conexion:
        consultas = correr_por_turno(conexion, carpeta / "consultas", configuracion)
    turnos = {fila[configuracion["columna"]] for filas in consultas.values() for fila in filas}
    salida = raiz / configuracion["salida"]
    salida.parent.mkdir(parents=True, exist_ok=True)
    origen = {"base": cuadre.get("parquet", RUTA_BASE.as_posix()), "turnos": len(turnos)}
    escribir_json(salida, {"consultas": consultas, "origen": origen})
    return len(turnos)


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


def juntar_totales(manifiesto: dict[str, Any], secciones: list[str]) -> dict[str, Any]:
    """Junta las cifras de control de las secciones del manifiesto que cuadra un reporte.

    Args:
        manifiesto: el manifiesto del generador.
        secciones: las secciones, como ``totales`` o ``totales_comercial``.

    Returns:
        Cada cifra por su código, con ``valor`` y ``decimales``, en el orden de las secciones.

    Raises:
        PunteroInvalidoError: si una sección no existe o un código se repite entre secciones.
    """
    totales: dict[str, Any] = {}
    for seccion in secciones:
        if seccion not in manifiesto:
            raise PunteroInvalidoError(f"Sección inexistente en el manifiesto: {seccion}")
        repetidas = sorted(totales.keys() & manifiesto[seccion].keys())
        if repetidas:
            raise PunteroInvalidoError(f"Cifras repetidas en la sección {seccion}: {repetidas}")
        totales.update(manifiesto[seccion])
    return totales


def juntar_adicionales(
    raiz: Path, totales: dict[str, Any], adicionales: list[dict[str, Any]]
) -> dict[str, Any]:
    """Suma a las cifras del manifiesto principal las de los manifiestos adicionales.

    Args:
        raiz: raíz del repo.
        totales: las cifras ya juntadas del manifiesto principal.
        adicionales: las entradas ``adicionales`` de cuadre.json, con ``manifiesto`` y, si no
            son solo ``totales``, ``secciones``.

    Returns:
        Todas las cifras por su código, primero las del principal y después las adicionales.

    Raises:
        PunteroInvalidoError: si una sección no existe o un código se repite entre manifiestos.
    """
    juntas = dict(totales)
    for adicional in adicionales:
        manifiesto = json.loads((raiz / adicional["manifiesto"]).read_text(encoding="utf-8"))
        secciones = adicional.get("secciones", list(SECCIONES_POR_DEFECTO))
        propias = juntar_totales(manifiesto, secciones)
        repetidas = sorted(juntas.keys() & propias.keys())
        if repetidas:
            raise PunteroInvalidoError(
                f"Cifras repetidas en {adicional['manifiesto']}: {repetidas}"
            )
        juntas.update(propias)
    return juntas


def cuadrar(
    consultas: dict[str, list[dict[str, Any]]],
    punteros: list[dict[str, Any]],
    totales: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Compara cada cifra de referencia con la del manifiesto, sin tolerancia.

    Args:
        consultas: las filas de cada consulta.
        punteros: las entradas ``cifras`` de cuadre.json, con su clave ``cifra``.
        totales: las cifras de las secciones del manifiesto, con ``valor`` y ``decimales``.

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
        # El valor de referencia se redondea a los decimales del manifiesto antes de comparar.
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


def abrir_base(raiz: Path) -> duckdb.DuckDBPyConnection:
    """Abre en solo lectura la base que construye dbt.

    Args:
        raiz: raíz del repo.

    Returns:
        La conexión abierta.

    Raises:
        FileNotFoundError: si la base no existe.
    """
    ruta_base = raiz / RUTA_BASE
    if not ruta_base.is_file():
        raise FileNotFoundError(f"No existe {RUTA_BASE.as_posix()}: correr construir_datos")
    return duckdb.connect(str(ruta_base), read_only=True)


def abrir_parquet(raiz: Path, carpeta: str) -> duckdb.DuckDBPyConnection:
    """Abre una base en memoria con una vista por cada Parquet de una carpeta.

    Args:
        raiz: raíz del repo.
        carpeta: ruta desde la raíz, como ``datos/salud``.

    Returns:
        La conexión abierta; cada vista se llama como su archivo.

    Raises:
        FileNotFoundError: si la carpeta no tiene ningún Parquet.
    """
    rutas = sorted((raiz / carpeta).glob("*.parquet"))
    if not rutas:
        raise FileNotFoundError(f"No hay Parquet en {carpeta}: correr construir_datos")
    conexion = duckdb.connect()
    for ruta in rutas:
        conexion.read_parquet(str(ruta)).create_view(ruta.stem)
    return conexion


def abrir_fuente(raiz: Path, cuadre: dict[str, Any]) -> duckdb.DuckDBPyConnection:
    """Abre de donde leen las consultas de un reporte.

    Args:
        raiz: raíz del repo.
        cuadre: cuadre.json de la referencia; ``parquet`` nombra la carpeta si no lee de dbt.

    Returns:
        La conexión sobre los Parquet o sobre la base de dbt.

    Raises:
        FileNotFoundError: si faltan los Parquet o la base.
    """
    return abrir_parquet(raiz, cuadre["parquet"]) if "parquet" in cuadre else abrir_base(raiz)


def extraer(raiz: Path, reporte: str) -> dict[str, Any]:
    """Arma el contenido de datos.json de un reporte.

    Args:
        raiz: raíz del repo.
        reporte: carpeta del reporte en ``reportes/``.

    Returns:
        ``{"consultas": ..., "cuadre": ..., "origen": ...}``; ``origen`` lleva la ruta y la semilla
        del manifiesto y el valor de cada cifra de control, para el overlay de origen.

    Raises:
        FileNotFoundError: si falta la base de dbt, los Parquet, las consultas o cuadre.json.
        PunteroInvalidoError: si un puntero o una sección de cuadre.json no es válido.
    """
    carpeta = raiz / CARPETA_REPORTES / reporte / CARPETA_REFERENCIA
    cuadre = json.loads((carpeta / "cuadre.json").read_text(encoding="utf-8"))
    # La base se abre antes de leer el manifiesto: sin ella, el aviso es construir los datos.
    with abrir_fuente(raiz, cuadre) as conexion:
        manifiesto = json.loads((raiz / cuadre["manifiesto"]).read_text(encoding="utf-8"))
        consultas = correr_consultas(conexion, carpeta / "consultas")
    totales = juntar_totales(manifiesto, cuadre.get("secciones", list(SECCIONES_POR_DEFECTO)))
    adicionales = cuadre.get("adicionales", [])
    totales = juntar_adicionales(raiz, totales, adicionales)
    origen: dict[str, Any] = {"manifiesto": cuadre["manifiesto"], "semilla": manifiesto["semilla"]}
    # La clave solo aparece si hay adicionales: el datos.json de un solo manifiesto no cambia.
    if adicionales:
        origen["adicionales"] = [adicional["manifiesto"] for adicional in adicionales]
    origen["totales"] = {cifra: total["valor"] for cifra, total in totales.items()}
    return {
        "consultas": consultas,
        "cuadre": cuadrar(consultas, cuadre["cifras"], totales),
        "origen": origen,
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
    parser.add_argument(
        "--por-turno", action="store_true", help="solo las cifras de los otros turnos"
    )
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if opciones.por_turno:
        extraer_por_turno(opciones.raiz, opciones.reporte)
        return 0
    contenido = extraer(opciones.raiz, opciones.reporte)
    ruta = opciones.raiz / CARPETA_REPORTES / opciones.reporte / CARPETA_REFERENCIA / "datos.json"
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
