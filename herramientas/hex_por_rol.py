"""Lista, por reporte, cada color con los roles que lo usan y los archivos donde aparece.

Entradas  : ``reportes/<reporte>/diseno/tokens.json`` (DTCG, con un modo por clave de ``color``) y
            los ``.tmdl``, ``.json`` y ``.svg`` de ``reportes/<reporte>/pbip``.
Salidas   : ``reportes/<reporte>/qa/hex_por_rol.md``: una fila por color con sus roles y sus
            archivos, y arriba los colores compartidos por 2 o más roles de un mismo modo, que se
            resuelven a mano antes de recolorear. Código de salida 0: es una lista, no un gate.
Ejecución : ``.venv/Scripts/python -m herramientas.hex_por_rol --reporte <reporte>``; reejecutable,
            reescribe su salida.
"""

import argparse
import json
import logging
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

from herramientas.medir_contraste import (
    CARPETA_CACHE_PBIP,
    EXTENSIONES_PBIP,
    PATRON_COLOR_LITERAL,
    extraer_colores,
    normalizar_color,
)

logger = logging.getLogger(__name__)

RAIZ = Path(__file__).resolve().parents[1]


def agrupar_roles(colores: dict[str, dict[str, str]]) -> dict[str, dict[str, list[str]]]:
    """Agrupa los roles de cada modo por el color que usan.

    Args:
        colores: por modo, el hex de cada rol, de ``extraer_colores``.

    Returns:
        Por color normalizado, los roles que lo usan en cada modo.
    """
    agrupados: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for modo, roles in colores.items():
        for rol, valor in roles.items():
            agrupados[normalizar_color(valor)][modo].append(rol)
    return {color: dict(modos) for color, modos in agrupados.items()}


def listar_compartidos(
    agrupados: dict[str, dict[str, list[str]]],
) -> dict[str, dict[str, list[str]]]:
    """Deja los colores que 2 o más roles comparten dentro de un mismo modo.

    Un color repetido entre el modo claro y el oscuro con roles distintos no es un riesgo: cada
    modo se recolorea por separado.

    Args:
        agrupados: salida de ``agrupar_roles``.

    Returns:
        Por color, solo los modos donde lo usan 2 o más roles.
    """
    compartidos = {}
    for color, modos in agrupados.items():
        en_conflicto = {modo: roles for modo, roles in modos.items() if len(roles) > 1}
        if en_conflicto:
            compartidos[color] = en_conflicto
    return compartidos


def contar_usos(carpeta_pbip: Path) -> dict[str, dict[str, int]]:
    """Cuenta cuántas veces aparece cada color literal en cada archivo del PBIP.

    Args:
        carpeta_pbip: carpeta del PBIP; se salta la caché ``.pbi/``.

    Returns:
        Por color normalizado, las apariciones por archivo (ruta relativa con barras).
    """
    usos: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for ruta in sorted(carpeta_pbip.rglob("*")):
        if ruta.suffix not in EXTENSIONES_PBIP or CARPETA_CACHE_PBIP in ruta.parts:
            continue
        texto = ruta.read_text(encoding="utf-8")
        relativa = ruta.relative_to(carpeta_pbip).as_posix()
        for literal in PATRON_COLOR_LITERAL.findall(texto):
            usos[normalizar_color(literal)][relativa] += 1
    return {color: dict(archivos) for color, archivos in usos.items()}


def describir_roles(modos: dict[str, list[str]]) -> str:
    """Escribe los roles de un color como ``modo: rol, rol`` separados por punto y coma."""
    return "; ".join(f"{modo}: {', '.join(roles)}" for modo, roles in modos.items())


def describir_usos(archivos: dict[str, int]) -> str:
    """Escribe cuántas veces aparece un color y en qué 3 archivos aparece más."""
    if not archivos:
        return "sin uso literal en el PBIP"
    principales = sorted(archivos.items(), key=lambda par: (-par[1], par[0]))[:3]
    detalle = ", ".join(f"{ruta} ({veces})" for ruta, veces in principales)
    return f"{sum(archivos.values())} en {len(archivos)} archivos: {detalle}"


def armar_lista(
    agrupados: dict[str, dict[str, list[str]]], usos: dict[str, dict[str, int]]
) -> str:
    """Arma el Markdown de la lista de colores.

    Args:
        agrupados: salida de ``agrupar_roles``.
        usos: salida de ``contar_usos``.

    Returns:
        El texto de ``hex_por_rol.md``, con los compartidos primero y todos los colores después.
    """
    compartidos = listar_compartidos(agrupados)
    lineas = ["# Colores por rol", ""]
    lineas += ["## Colores compartidos por 2 o más roles de un mismo modo", ""]
    if compartidos:
        lineas += [
            "Antes de recolorear, decidir a mano a qué rol sigue cada uso de estos colores.",
            "",
            "| Color | Roles que lo comparten | Usos literales en el PBIP |",
            "|---|---|---|",
        ]
        for color, modos in sorted(compartidos.items()):
            fila = (color, describir_roles(modos), describir_usos(usos.get(color, {})))
            lineas.append("| " + " | ".join(fila) + " |")
    else:
        lineas.append("Ninguno: cada color de un modo es de un solo rol.")
    lineas += ["", "## Todos los colores", "", "| Color | Roles | Usos literales en el PBIP |"]
    lineas.append("|---|---|---|")
    for color, modos in sorted(agrupados.items()):
        fila = (color, describir_roles(modos), describir_usos(usos.get(color, {})))
        lineas.append("| " + " | ".join(fila) + " |")
    return "\n".join(lineas) + "\n"


def listar_reporte(carpeta: Path) -> tuple[str, int]:
    """Arma la lista de colores de un reporte.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        El Markdown de ``hex_por_rol.md`` y cuántos colores comparten 2 o más roles.

    Raises:
        KeyError: si los tokens no declaran ``color``.
        ValueError: si un color de los tokens no es un hex de 6 u 8 dígitos.
    """
    tokens = json.loads((carpeta / "diseno" / "tokens.json").read_text(encoding="utf-8"))
    agrupados = agrupar_roles(extraer_colores(tokens))
    texto = armar_lista(agrupados, contar_usos(carpeta / "pbip"))
    return texto, len(listar_compartidos(agrupados))


def main(argumentos: Sequence[str] | None = None) -> int:
    """Escribe la lista de colores por rol de un reporte.

    Args:
        argumentos: argumentos de la línea de comandos; None, los del proceso.

    Returns:
        0 siempre: la lista informa, no decide.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reporte", required=True, help="carpeta dentro de reportes/")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    carpeta = RAIZ / "reportes" / opciones.reporte
    texto, compartidos = listar_reporte(carpeta)
    salida = carpeta / "qa" / "hex_por_rol.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    # newline vacío no traduce los saltos: la evidencia queda en LF también en Windows.
    salida.write_text(texto, encoding="utf-8", newline="")
    logger.info(
        "Lista de colores de %s en %s: %d compartidos por 2 o más roles",
        opciones.reporte,
        salida,
        compartidos,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
