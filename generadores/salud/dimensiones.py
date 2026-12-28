"""Construye los catálogos del origen y la dimensión de fechas.

Entradas  : los parámetros del sector.
Salidas   : una tabla de Arrow por catálogo, con una fila por valor, y el calendario por día.
"""

import pyarrow as pa

from generadores.comun.calendario import construir_calendario
from generadores.salud.parametros import Parametros

# En este orden, la posición es la clave.
TIPOS_CONTRATO = ("Plazo fijo", "Indeterminado")
ID_PLAZO_FIJO = 1
ID_INDETERMINADO = 2
TRAMOS_ANTIGUEDAD = ("Hasta 3 meses", "3 a 12 meses", "1 a 3 años", "Más de 3 años")


def construir_catalogo(clave: str, nombre: str, valores: list[str]) -> pa.Table:
    """Arma un catálogo de clave correlativa y nombre.

    Args:
        clave: nombre de la columna de la clave.
        nombre: nombre de la columna del texto.
        valores: los textos en el orden de su clave.

    Returns:
        Una fila por valor.
    """
    return pa.table(
        {
            clave: pa.array(range(1, len(valores) + 1), pa.int8()),
            nombre: pa.array(valores, pa.string()),
        }
    )


def construir_motivos(parametros: Parametros) -> pa.Table:
    """Arma el catálogo de motivos de salida.

    Args:
        parametros: los parámetros.

    Returns:
        Una fila por motivo, con quién responde y si da acción.
    """
    motivos = parametros["motivo"]
    return pa.table(
        {
            "IdMotivo": pa.array(range(1, len(motivos) + 1), pa.int8()),
            "NombreMotivo": pa.array([m["nombre"] for m in motivos], pa.string()),
            "Responsable": pa.array([m.get("responsable") for m in motivos], pa.string()),
            "DaAccion": pa.array([m["da_accion"] for m in motivos], pa.bool_()),
        }
    )


def construir_dimensiones(parametros: Parametros) -> dict[str, pa.Table]:
    """Arma todos los catálogos del sector.

    Args:
        parametros: los parámetros.

    Returns:
        Cada tabla por su nombre.
    """
    sector = parametros["sector"]
    return {
        "servicio": construir_catalogo(
            "IdServicio", "NombreServicio", [s["nombre"] for s in parametros["servicio"]]
        ),
        "grupo": construir_catalogo(
            "IdGrupo", "NombreGrupo", [g["nombre"] for g in parametros["grupo"]]
        ),
        "motivo": construir_motivos(parametros),
        "tipo_contrato": construir_catalogo(
            "IdTipoContrato", "NombreTipoContrato", list(TIPOS_CONTRATO)
        ),
        "antiguedad": construir_catalogo(
            "IdAntiguedad", "NombreAntiguedad", list(TRAMOS_ANTIGUEDAD)
        ),
        "calendario": construir_calendario(sector["calendario_desde"], sector["calendario_hasta"]),
    }
