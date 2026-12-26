"""Evalúa la prueba de seguridad por servicio (C9) y la igualdad de las 2 copias (C10).

Entradas  : la medición de ``probar_rls.ps1`` (filas y cifras por cuenta, y el cuadre sin rol y
            como RRHH), las cuentas de ``armar_copia_interna`` y el TMDL de la copia interna.
Salidas   : ``reportes/retencion-salud/qa/rls.json``: por cuenta, sus filas y si cumple, el
            resultado de C10 y la huella del modelo medido.
Ejecución : lo llama ``herramientas/probar_rls.ps1``; sale con 0 si todo cumple y con 1 si no.
            Con ``--listar-cuentas`` escribe en JSON las cuentas que se prueban.
"""

import argparse
import json
import logging
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from herramientas.armar_copia_interna import DOMINIO, MODELO_INTERNO, listar_accesos
from herramientas.cuadre_modelo import calcular_huella

RAIZ = Path(__file__).resolve().parents[1]
RUTA_EVIDENCIA = RAIZ / "reportes" / "retencion-salud" / "qa" / "rls.json"
CUENTA_SIN_ACCESO = f"sin.acceso@{DOMINIO}"
CUENTA_DE_CONTROL = f"rrhh@{DOMINIO}"
TABLAS_POR_SERVICIO = ("Servicio", "Movimiento", "Dotacion", "Plaza", "Contrato")
# El motor suma en paralelo: 2 lecturas de la misma cifra pueden diferir en el último decimal.
DECIMALES_COMPARACION = 9
CODIGO_SALIDA_NO_CUMPLE = 1
# Con un solo servicio visible, el subtítulo del gráfico por servicio no compara y queda vacío.
FRASE_SIN_COMPARACION = "SubtituloServicios"
# El de la tabla describe las filas visibles, y la copia pública nunca muestra un solo servicio.
FRASE_DE_LA_TABLA = "SubtituloTabla"

logger = logging.getLogger(__name__)


def listar_cuentas() -> dict[str, list[int]]:
    """Arma las cuentas que se prueban, con los servicios que debe ver cada una.

    Returns:
        Los IdServicio de cada cuenta; la cuenta sin acceso va primero y sin ninguno.
    """
    cuentas: dict[str, list[int]] = {CUENTA_SIN_ACCESO: []}
    for cuenta, servicio in listar_accesos():
        cuentas.setdefault(cuenta, []).append(servicio)
    return cuentas


def redondear(valor: Any) -> Any:
    """Redondea un número para compararlo; deja igual un texto o un vacío."""
    return round(valor, DECIMALES_COMPARACION) if isinstance(valor, float) else valor


def contar_filas(filas: Sequence[Mapping[str, Any]], tabla: str) -> dict[int, int]:
    """Cuenta las filas de una tabla por servicio."""
    return {fila["IdServicio"]: fila["Filas"] for fila in filas if fila["Tabla"] == tabla}


def indexar_cifras(cifras: Sequence[Mapping[str, Any]]) -> dict[int | None, dict[str, Any]]:
    """Indexa las cifras por servicio; la fila sin filtro queda en la clave None."""
    return {
        None if fila["EsTotal"] else fila["IdServicio"]: {
            nombre: redondear(valor)
            for nombre, valor in fila.items()
            if nombre not in ("IdServicio", "EsTotal")
        }
        for fila in cifras
    }


def revisar_filas(
    cuenta: str,
    servicios: Sequence[int],
    medida: Mapping[str, Any],
    sin_rol: Mapping[str, Any],
) -> list[str]:
    """Revisa que la cuenta vea todas las filas de sus servicios y ninguna de los demás.

    Args:
        cuenta: la cuenta probada.
        servicios: los IdServicio que le tocan.
        medida: lo que vio la cuenta.
        sin_rol: lo que se ve sin la seguridad.

    Returns:
        Un motivo por cada diferencia.
    """
    motivos = []
    for tabla in TABLAS_POR_SERVICIO:
        completas = contar_filas(sin_rol["filas"], tabla)
        esperadas = {servicio: completas[servicio] for servicio in servicios}
        vistas = contar_filas(medida["filas"], tabla)
        if vistas != esperadas:
            motivos.append(f"{tabla}: ve {vistas} y le toca {esperadas}")
    accesos = sorted(
        (fila["Cuenta"], fila["IdServicio"])
        for fila in medida["filas"]
        if fila["Tabla"] == "Acceso"
    )
    if accesos != [(cuenta, servicio) for servicio in sorted(servicios)]:
        motivos.append(f"Acceso: ve filas que no son suyas o le faltan: {accesos}")
    return motivos


def revisar_cifras(
    servicios: Sequence[int], medida: Mapping[str, Any], sin_rol: Mapping[str, Any]
) -> list[str]:
    """Revisa las cifras y las frases de la cuenta contra las mismas sin la seguridad.

    Con un solo servicio visible, la fila sin filtro debe decir lo mismo que ese servicio elegido,
    salvo los 2 subtítulos que hablan de la lista de servicios.

    Args:
        servicios: los IdServicio que le tocan.
        medida: lo que vio la cuenta.
        sin_rol: lo que se ve sin la seguridad.

    Returns:
        Un motivo por cada diferencia.
    """
    vistas = indexar_cifras(medida["cifras"])
    completas = indexar_cifras(sin_rol["cifras"])
    if not servicios:
        con_valor = [
            f"{nombre}={valor}"
            for fila in vistas.values()
            for nombre, valor in fila.items()
            if isinstance(valor, int | float) and valor != 0
        ]
        return [f"Sin acceso y con cifras: {con_valor}"] if con_valor else []

    if len(servicios) == 1:
        propia = {**completas[servicios[0]], FRASE_SIN_COMPARACION: None}
        del propia[FRASE_DE_LA_TABLA]
        esperadas = {servicios[0]: propia, None: propia}
        vistas = {
            clave: {n: v for n, v in fila.items() if n != FRASE_DE_LA_TABLA}
            for clave, fila in vistas.items()
        }
    else:
        esperadas = {clave: completas[clave] for clave in [*servicios, None]}
    motivos = []
    for clave in sorted(vistas.keys() | esperadas.keys(), key=str):
        vista = vistas.get(clave, {})
        esperada = esperadas.get(clave, {})
        distintas = sorted(
            nombre
            for nombre in vista.keys() | esperada.keys()
            if vista.get(nombre) != esperada.get(nombre)
        )
        if distintas:
            fila = "sin filtro" if clave is None else f"servicio {clave}"
            detalle = ", ".join(
                f"{nombre}: {vista.get(nombre)!r} y se espera {esperada.get(nombre)!r}"
                for nombre in distintas
            )
            motivos.append(f"Cifras, {fila}: {detalle}")
    return motivos


def comparar_copias(medicion: Mapping[str, Any]) -> dict[str, Any]:
    """Compara el cuadre completo sin rol con el mismo cuadre visto como RRHH (C10).

    Args:
        medicion: la medición, con ``cuadre.sin_rol`` y ``cuadre.rrhh``.

    Returns:
        Cuántas cifras se compararon y los códigos distintos.
    """
    sin_rol, rrhh = (
        {fila["Codigo"]: redondear(fila["Obtenido"]) for fila in medicion["cuadre"][clave]}
        for clave in ("sin_rol", "rrhh")
    )
    distintas = sorted(
        codigo
        for codigo in sin_rol.keys() | rrhh.keys()
        if codigo not in sin_rol or codigo not in rrhh or sin_rol[codigo] != rrhh[codigo]
    )
    return {"cuenta": CUENTA_DE_CONTROL, "comparadas": len(sin_rol), "distintas": distintas}


def armar_evidencia(medicion: Mapping[str, Any], huella: str) -> dict[str, Any]:
    """Arma la evidencia de C9 y C10 a partir de la medición.

    Args:
        medicion: ``medido``, ``desktop``, ``sin_rol``, ``cuentas`` y ``cuadre``.
        huella: la huella del TMDL de la copia interna.

    Returns:
        La evidencia, lista para guardar como JSON.
    """
    sin_rol = medicion["sin_rol"]
    cuentas = []
    for cuenta, servicios in listar_cuentas().items():
        medida = medicion["cuentas"][cuenta]
        motivos = revisar_filas(cuenta, servicios, medida, sin_rol) + revisar_cifras(
            servicios, medida, sin_rol
        )
        cuentas.append(
            {
                "cuenta": cuenta,
                "servicios": servicios,
                "filas": {
                    tabla: sum(contar_filas(medida["filas"], tabla).values())
                    for tabla in TABLAS_POR_SERVICIO
                },
                "diferencias": motivos,
            }
        )
    return {
        "medido": medicion["medido"],
        "desktop": medicion["desktop"],
        "huella": huella,
        "cuentas": cuentas,
        "copias": comparar_copias(medicion),
    }


def listar_fallas(evidencia: Mapping[str, Any]) -> list[str]:
    """Reúne las diferencias de una evidencia.

    Args:
        evidencia: el contenido de ``rls.json``.

    Returns:
        Un motivo por diferencia; vacío si C9 y C10 cumplen.
    """
    fallas = [
        f"{cuenta['cuenta']}: {motivo}"
        for cuenta in evidencia["cuentas"]
        for motivo in cuenta["diferencias"]
    ]
    copias = evidencia["copias"]
    if copias["distintas"] or not copias["comparadas"]:
        fallas.append(
            f"C10: {len(copias['distintas'])} cifras distintas, {copias['distintas'][:5]}"
        )
    return fallas


def main(argumentos: Sequence[str] | None = None) -> int:
    """Punto de entrada: escribe la evidencia de una medición y dice si cumple.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 si C9 y C10 cumplen, 1 si no.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    origen = parser.add_mutually_exclusive_group(required=True)
    origen.add_argument("--medicion", type=Path, help="JSON de probar_rls.ps1")
    origen.add_argument("--listar-cuentas", action="store_true", help="cuentas que se prueban")
    opciones = parser.parse_args(argumentos)
    if opciones.listar_cuentas:
        print(json.dumps(list(listar_cuentas())))  # noqa: T201
        return 0

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    medicion = json.loads(opciones.medicion.read_text(encoding="utf-8-sig"))
    evidencia = armar_evidencia(medicion, calcular_huella(MODELO_INTERNO / "definition"))
    texto = json.dumps(evidencia, ensure_ascii=False, indent=2) + "\n"
    RUTA_EVIDENCIA.write_text(texto, encoding="utf-8", newline="")
    fallas = listar_fallas(evidencia)
    if fallas:
        logger.error("No cumple:\n%s", "\n".join(fallas))
        return CODIGO_SALIDA_NO_CUMPLE
    logger.info(
        "Cumplen %d cuentas y %d cifras iguales en las 2 copias",
        len(evidencia["cuentas"]),
        evidencia["copias"]["comparadas"],
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
