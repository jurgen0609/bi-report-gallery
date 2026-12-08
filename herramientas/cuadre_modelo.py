"""Cuadra las cifras de control del generador y del prototipo con las que calcula el modelo.

Entradas  : ``reportes/<reporte>/qa/cuadre.json`` (manifiesto del sector, códigos de cifra y, si
            el reporte tiene prototipo, su ``datos.json``), el TMDL del PBIP y, para escribir la
            evidencia, la medición de ``cuadrar_modelo.ps1``.
Salidas   : ``reportes/<reporte>/qa/cuadre-modelo.json``: esperado, obtenido y si cuadra por cifra,
            más la huella del TMDL medido. La capa ``cuadre_modelo`` del gate la vuelve a evaluar.
Ejecución : lo llama ``herramientas/cuadrar_modelo.ps1``; sale con 0 si todo cuadra y con 1 si no.
"""

import argparse
import hashlib
import json
import logging
from collections.abc import Mapping, Sequence
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, NamedTuple

RAIZ = Path(__file__).resolve().parents[1]
PATRON_DEFINICION = "*.SemanticModel/definition"
CODIGO_SALIDA_NO_CUADRA = 1
# Las medidas son de coma flotante y el prototipo suma decimales: se comparan a 4 decimales.
DECIMALES_PROTOTIPO = 4

logger = logging.getLogger(__name__)


class CifraEsperada(NamedTuple):
    """Cifra de control con la precisión con que la entrega el generador.

    Attributes:
        codigo: código de la cifra en el manifiesto, o ``consulta/clave/columna`` del prototipo.
        valor: valor esperado; None si el prototipo deja la celda vacía.
        decimales: decimales significativos; 0 exige igualdad exacta.
    """

    codigo: str
    valor: Decimal | None
    decimales: int


class CuadreInvalidoError(Exception):
    """El cuadre no se puede dar por bueno: lleva la causa en una línea y el detalle por cifra."""

    def __init__(self, detalle: str, salida: str = "") -> None:
        """Guarda la causa y el detalle.

        Args:
            detalle: causa en una línea.
            salida: una línea por cifra que no cuadra, si hay.
        """
        super().__init__(detalle)
        self.detalle = detalle
        self.salida = salida


def leer_consulta(
    consulta: str, filas: Sequence[Mapping[str, Any]], clave: str | None, omitir: set[str]
) -> list[CifraEsperada]:
    """Convierte cada celda de una consulta del prototipo en una cifra esperada.

    Args:
        consulta: nombre de la consulta en ``datos.json``.
        filas: sus filas.
        clave: columna que identifica cada fila.
        omitir: columnas que no son un valor del modelo.

    Returns:
        Una cifra por celda, con el código ``consulta/clave/columna``.

    Raises:
        CuadreInvalidoError: si no hay filas o la clave no las identifica una a una.
    """
    claves = [fila.get(clave) for fila in filas]
    if not claves or None in claves or len(set(claves)) != len(claves):
        raise CuadreInvalidoError(
            f"Prototipo inválido: {consulta} no tiene filas o una clave única por fila"
        )
    paso = Decimal(1).scaleb(-DECIMALES_PROTOTIPO)
    return [
        CifraEsperada(
            f"{consulta}/{fila[clave]}/{columna}",
            None if valor is None else Decimal(valor).quantize(paso, ROUND_HALF_UP),
            DECIMALES_PROTOTIPO,
        )
        for fila in filas
        for columna, valor in fila.items()
        if columna != clave and columna not in omitir
    ]


def leer_prototipo(raiz: Path, seccion: Mapping[str, Any]) -> list[CifraEsperada]:
    """Lee las cifras del prototipo aprobado que el modelo tiene que reproducir.

    Args:
        raiz: raíz del repo.
        seccion: ``datos`` (ruta de ``datos.json``), ``claves`` (columna clave por consulta) y
            ``omitir`` (consultas y columnas que no se comparan).

    Returns:
        Una cifra por celda de cada consulta no omitida.
    """
    texto = (raiz / seccion["datos"]).read_text(encoding="utf-8")
    consultas = json.loads(texto, parse_float=Decimal)["consultas"]
    omitir = set(seccion["omitir"])
    return [
        cifra
        for consulta, filas in consultas.items()
        if consulta not in omitir
        for cifra in leer_consulta(consulta, filas, seccion["claves"].get(consulta), omitir)
    ]


def leer_esperadas(raiz: Path, carpeta: Path) -> dict[str, CifraEsperada]:
    """Lee las cifras que el reporte tiene que cuadrar: del manifiesto y del prototipo.

    Args:
        raiz: raíz del repo.
        carpeta: ``reportes/<reporte>``.

    Returns:
        Cada cifra por su código: las de ``cuadre.json`` en su orden y después las del prototipo.

    Raises:
        CuadreInvalidoError: si falta la configuración, el manifiesto no trae una cifra o una
            consulta del prototipo no se puede identificar.
    """
    ruta = carpeta / "qa" / "cuadre.json"
    if not ruta.is_file():
        raise CuadreInvalidoError(f"Falta {carpeta.name}/qa/cuadre.json")
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    manifiesto = json.loads((raiz / configuracion["manifiesto"]).read_text(encoding="utf-8"))
    totales = manifiesto["totales"]
    faltantes = [codigo for codigo in configuracion["cifras"] if codigo not in totales]
    if faltantes or not configuracion["cifras"]:
        causa = ", ".join(faltantes) or "la lista está vacía"
        raise CuadreInvalidoError(f"Cifra inválida en {carpeta.name}: {causa}")
    esperadas = [
        CifraEsperada(codigo, Decimal(totales[codigo]["valor"]), totales[codigo]["decimales"])
        for codigo in configuracion["cifras"]
    ]
    if "prototipo" in configuracion:
        esperadas += leer_prototipo(raiz, configuracion["prototipo"])
    return {cifra.codigo: cifra for cifra in esperadas}


def buscar_definicion(carpeta_pbip: Path) -> Path:
    """Ubica la carpeta ``definition`` del único modelo semántico del PBIP.

    Args:
        carpeta_pbip: carpeta que contiene el ``.pbip``.

    Returns:
        La carpeta con el TMDL.

    Raises:
        CuadreInvalidoError: si no hay exactamente un modelo.
    """
    definiciones = sorted(carpeta_pbip.glob(PATRON_DEFINICION))
    if len(definiciones) != 1:
        raise CuadreInvalidoError(
            f"Se esperaba un modelo semántico en {carpeta_pbip.name}; hay {len(definiciones)}"
        )
    return definiciones[0]


def calcular_huella(carpeta_definicion: Path) -> str:
    """Calcula la huella sha256 del TMDL: rutas relativas y contenido de cada archivo.

    Args:
        carpeta_definicion: carpeta ``definition`` del modelo.

    Returns:
        La huella en hexadecimal.
    """
    huella = hashlib.sha256()
    # Orden por la ruta en texto: Path ordena sin mayúsculas en Windows y con ellas en Linux.
    archivos = sorted(
        (ruta.relative_to(carpeta_definicion).as_posix(), ruta)
        for ruta in carpeta_definicion.rglob("*")
        if ruta.is_file()
    )
    for relativa, ruta in archivos:
        # Desktop escribe CRLF y git guarda LF: sin normalizar, la huella del CI no sería la local.
        contenido = ruta.read_bytes().replace(b"\r\n", b"\n")
        huella.update(relativa.encode("utf-8") + b"\0")
        huella.update(contenido + b"\0")
    return huella.hexdigest()


def comparar(esperada: CifraEsperada, obtenido: float | None) -> str | None:
    """Compara una cifra del modelo con la del generador.

    Args:
        esperada: la cifra del manifiesto o del prototipo.
        obtenido: el valor que calcula el modelo; None si lo deja en blanco.

    Returns:
        None si cuadra; si no, el motivo en una línea.
    """
    if esperada.valor is None:
        if obtenido is None:
            return None
        return f"{esperada.codigo}: el prototipo la deja vacía y el modelo da {obtenido}"
    if obtenido is None:
        return f"{esperada.codigo}: el modelo no la calcula"
    # str evita el ruido binario del float.
    valor = Decimal(str(obtenido))
    # Sin decimales es un conteo: se exige igualdad exacta, sin redondeo.
    if esperada.decimales:
        valor = valor.quantize(Decimal(1).scaleb(-esperada.decimales), ROUND_HALF_UP)
    if valor != esperada.valor:
        return f"{esperada.codigo}: el modelo da {obtenido} y se espera {esperada.valor}"
    return None


def armar_evidencia(
    esperadas: Mapping[str, CifraEsperada], medicion: Mapping[str, Any], huella: str
) -> dict[str, Any]:
    """Arma la evidencia del cuadre a partir de la medición del modelo.

    Args:
        esperadas: las cifras esperadas, por código.
        medicion: ``medido``, ``desktop`` y ``cifras`` con ``codigo`` y ``obtenido``.
        huella: la huella del TMDL que Desktop tenía abierto.

    Returns:
        La evidencia, lista para guardar como JSON.
    """
    medidas = {fila["codigo"]: fila["obtenido"] for fila in medicion["cifras"]}
    cifras = [
        {
            "codigo": codigo,
            "esperado": None if esperada.valor is None else str(esperada.valor),
            "obtenido": medidas.get(codigo),
            "cuadra": comparar(esperada, medidas.get(codigo)) is None,
        }
        for codigo, esperada in esperadas.items()
    ]
    return {
        "medido": medicion["medido"],
        "desktop": medicion["desktop"],
        "huella": huella,
        "cifras": cifras,
    }


def evaluar_cuadre(
    esperadas: Mapping[str, CifraEsperada], evidencia: Mapping[str, Any] | None, huella: str
) -> str:
    """Vuelve a evaluar la evidencia contra lo esperado y el TMDL del momento.

    Args:
        esperadas: las cifras esperadas de hoy, por código.
        evidencia: el contenido de ``cuadre-modelo.json``; None si no existe.
        huella: la huella del TMDL actual.

    Returns:
        El detalle: cuántas cifras cuadran y cuándo se midió.

    Raises:
        CuadreInvalidoError: si falta la evidencia, el TMDL cambió, falta una cifra o no cuadra.
    """
    if evidencia is None:
        raise CuadreInvalidoError("Falta la evidencia: correr herramientas/cuadrar_modelo.ps1")
    if evidencia["huella"] != huella:
        raise CuadreInvalidoError(
            "El TMDL cambió después de la medición: correr herramientas/cuadrar_modelo.ps1"
        )
    medidas = {fila["codigo"]: fila["obtenido"] for fila in evidencia["cifras"]}
    motivos = [
        motivo
        for codigo, esperada in esperadas.items()
        if (motivo := comparar(esperada, medidas.get(codigo))) is not None
    ]
    if motivos:
        raise CuadreInvalidoError(
            f"Cifras de control que no cuadran con el modelo: {len(motivos)}", "\n".join(motivos)
        )
    return f"{len(esperadas)} cifras cuadran con el modelo medido el {evidencia['medido']}"


def leer_evidencia(ruta: Path) -> dict[str, Any] | None:
    """Lee la evidencia del cuadre.

    Args:
        ruta: archivo de la evidencia.

    Returns:
        Su contenido, o None si no existe.
    """
    if not ruta.is_file():
        return None
    return json.loads(ruta.read_text(encoding="utf-8"))


def evaluar_reporte(raiz: Path, carpeta: Path) -> str:
    """Evalúa la evidencia versionada de un reporte.

    Args:
        raiz: raíz del repo.
        carpeta: ``reportes/<reporte>``.

    Returns:
        El detalle del cuadre.
    """
    esperadas = leer_esperadas(raiz, carpeta)
    huella = calcular_huella(buscar_definicion(carpeta / "pbip"))
    evidencia = leer_evidencia(carpeta / "qa" / "cuadre-modelo.json")
    return evaluar_cuadre(esperadas, evidencia, huella)


def main(argumentos: Sequence[str] | None = None) -> int:
    """Punto de entrada: escribe la evidencia de una medición y dice si cuadra.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 si todas las cifras cuadran, 1 si no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    parser.add_argument("--medicion", type=Path, required=True, help="JSON de cuadrar_modelo.ps1")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpeta = RAIZ / "reportes" / opciones.reporte
    medicion = json.loads(opciones.medicion.read_text(encoding="utf-8-sig"))
    esperadas = leer_esperadas(RAIZ, carpeta)
    huella = calcular_huella(buscar_definicion(carpeta / "pbip"))
    evidencia = armar_evidencia(esperadas, medicion, huella)
    texto = json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n"
    # newline vacío no traduce los saltos: la evidencia queda en LF también en Windows.
    (carpeta / "qa" / "cuadre-modelo.json").write_text(texto, encoding="utf-8", newline="")
    try:
        logger.info(evaluar_cuadre(esperadas, evidencia, huella))
    except CuadreInvalidoError as error:
        logger.error("%s\n%s", error.detalle, error.salida)
        return CODIGO_SALIDA_NO_CUADRA
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
