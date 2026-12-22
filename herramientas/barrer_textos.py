"""Revisa lo que dicen las medidas de texto de un reporte en cada estado de sus filtros.

Entradas  : uno o varios JSON ``{estado: {medida: valor}}`` con cada medida en cada estado
            (los que escriben las consultas por estado de cada reporte), y
            ``reportes/<reporte>/qa/textos.json``: ``ancho`` (máximo de caracteres por medida),
            ``titulares`` (medidas de titular) y ``omitir`` (expresiones de las medidas que no son
            texto visible).
Salidas   : un hallazgo por línea, con su estado, su medida y su regla.
Ejecución : ``.venv/Scripts/python -m herramientas.barrer_textos --reporte finanzas-banca
            medidas_p1.json medidas_p2.json``. Sale con 0 sin hallazgos y con 1 si hay.
"""

import argparse
import html
import json
import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parents[1]
RUTA_AJUSTES = "qa/textos.json"
PLURALES = (
    "agencias|alumnos|avisos|días|equipos|grupos|horas|líneas|meses|operaciones|productos|puntos|"
    "rubros|toneladas|zonas"
)
BLOQUES = re.compile(r"</?(?:div|p|br|li|ul|ol|tr|table|h[1-6])\b[^>]*>", re.IGNORECASE)
ETIQUETA = re.compile(r"<[^>]+>")
SIN_TEXTO = re.compile(r"<(style|script|svg)\b.*?</\1>", re.IGNORECASE | re.DOTALL)
# Cada regla: código y patrón que no puede aparecer en un texto visible.
REGLAS = (
    # Una unidad, un paréntesis o una preposición sin lo que las acompaña: una pieza llegó vacía.
    ("sin-valor", re.compile(r"(?<![\d%)])[ \u00a0]+M\b|\(\s*\)|\S[ \u00a0]+[.,:;](?=\s|$)")),
    ("sin-valor", re.compile(r"\b(?:a|al|de|del|en|por|vs|y)[ \u00a0]*[.,](?=\s|$)")),
    ("espacio-doble", re.compile(r"\S {2,}\S")),
    ("cero-con-signo", re.compile(r"(?<![\w.,])[+−-]0(?:\.0+)?(?![.,]?\d)")),
    ("singular", re.compile(rf"(?<![\d.,])1[ \u00a0](?:{PLURALES})\b")),
    ("punto-y-coma", re.compile(";")),
)
PALABRAS_DE_ARRANQUE = 2


@dataclass(frozen=True)
class Hallazgo:
    """Una regla que un texto no cumple en un estado."""

    estado: str
    medida: str
    regla: str
    fragmento: str

    def __str__(self) -> str:
        """El hallazgo en una línea."""
        return f"{self.estado} | {self.medida} | {self.regla} | {self.fragmento}"


def extraer_visible(valor: str) -> str:
    """El texto que se lee de un valor, con un salto de línea por cada bloque de HTML."""
    texto = SIN_TEXTO.sub("", valor)
    texto = ETIQUETA.sub("", BLOQUES.sub("\n", texto))
    lineas = (linea.strip() for linea in html.unescape(texto).split("\n"))
    return "\n".join(linea for linea in lineas if linea)


def recorrer(nodo: object, estado: str, medida: str) -> Iterator[tuple[str, str, object]]:
    """Cada valor suelto de un estado, con el nombre de la medida o columna que lo trae.

    Una celda en blanco de una lista de filas (un mes sin dato) no es un texto vacío: se omite.

    Args:
        nodo: diccionario, lista o valor del JSON de un estado.
        estado: clave del estado.
        medida: última clave de diccionario recorrida.

    Yields:
        Tuplas ``(estado, medida, valor)``.
    """
    if isinstance(nodo, dict):
        for clave, hijo in nodo.items():
            yield from recorrer(hijo, estado, clave)
    elif isinstance(nodo, list):
        for hijo in nodo:
            yield from (celda for celda in recorrer(hijo, estado, medida) if celda[2] is not None)
    else:
        yield estado, medida, nodo


def revisar_texto(estado: str, medida: str, valor: str, ajustes: dict) -> list[Hallazgo]:
    """Las reglas que un texto no cumple.

    Args:
        estado: clave del estado de los filtros.
        medida: nombre de la medida.
        valor: lo que devolvió la medida, como texto plano o HTML.
        ajustes: contenido de ``qa/textos.json``.

    Returns:
        Un hallazgo por regla incumplida; vacío si el texto cumple.
    """
    if valor.startswith("ERROR:"):
        return [Hallazgo(estado, medida, "error-del-motor", valor[:120])]
    visible = extraer_visible(valor)
    if not visible:
        return [Hallazgo(estado, medida, "vacio", "")]
    hallazgos = [
        Hallazgo(estado, medida, regla, visible[max(0, hallado.start() - 30) : hallado.end() + 10])
        for regla, patron in REGLAS
        for hallado in [patron.search(visible)]
        if hallado
    ]
    maximo = ajustes.get("ancho", {}).get(medida)
    if maximo and len(visible) > maximo:
        hallazgos.append(Hallazgo(estado, medida, "ancho", f"{len(visible)} de {maximo}"))
    if medida in ajustes.get("titulares", []) and visible[0].islower():
        hallazgos.append(Hallazgo(estado, medida, "frase-incompleta", visible[:40]))
    return hallazgos


def revisar_arranques(arranques: dict[str, set[str]]) -> list[Hallazgo]:
    """Los titulares de medidas distintas que empiezan igual, o sea, con la misma estructura."""
    medidas = sorted(arranques)
    return [
        Hallazgo("todos", f"{primera} y {segunda}", "titular-repetido", ", ".join(sorted(comunes)))
        for indice, primera in enumerate(medidas)
        for segunda in medidas[indice + 1 :]
        if (comunes := arranques[primera] & arranques[segunda])
    ]


def barrer(estados: list[dict], ajustes: dict) -> tuple[int, list[Hallazgo]]:
    """Revisa todos los textos de los estados.

    Args:
        estados: el contenido de cada JSON de medidas.
        ajustes: contenido de ``qa/textos.json``.

    Returns:
        Cuántos textos se revisaron y los hallazgos.
    """
    omitir = [re.compile(expresion) for expresion in ajustes.get("omitir", [])]
    revisados = 0
    hallazgos: list[Hallazgo] = []
    arranques: dict[str, set[str]] = {}
    for contenido in estados:
        for clave, nodo in contenido.items():
            for estado, medida, valor in recorrer(nodo, clave, clave):
                omitida = any(patron.search(medida) for patron in omitir)
                if omitida or not (valor is None or isinstance(valor, str)):
                    continue
                revisados += 1
                hallazgos += revisar_texto(estado, medida, valor or "", ajustes)
                if valor and medida in ajustes.get("titulares", []):
                    palabras = extraer_visible(valor).split()[:PALABRAS_DE_ARRANQUE]
                    arranques.setdefault(medida, set()).add(" ".join(palabras))
    return revisados, hallazgos + revisar_arranques(arranques)


def leer_json(ruta: Path) -> dict:
    """Un JSON en UTF-8, con o sin BOM."""
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def main(argumentos: list[str] | None = None) -> int:
    """Barre los textos de un reporte.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 sin hallazgos, 1 con hallazgos o sin textos que revisar.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    parser.add_argument("medidas", nargs="+", type=Path, help="JSON de medidas por estado")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ajustes = leer_json(RAIZ / "reportes" / opciones.reporte / RUTA_AJUSTES)
    revisados, hallazgos = barrer([leer_json(ruta) for ruta in opciones.medidas], ajustes)
    for hallazgo in hallazgos:
        logger.warning("%s", hallazgo)
    logger.info("%d textos revisados, %d hallazgos", revisados, len(hallazgos))
    return 1 if hallazgos or not revisados else 0


if __name__ == "__main__":
    raise SystemExit(main())
