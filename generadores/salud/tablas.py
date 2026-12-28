"""Convierte personas, contratos, plazas y cargas en tablas de Arrow con su clave.

Entradas  : los objetos de la simulación y las cargas con sus errores.
Salidas   : las tablas limpias y las del origen, por nombre.
"""

from datetime import date

import pyarrow as pa

from generadores.salud.contratos import Contrato
from generadores.salud.errores import TABLAS, Carga, Fila
from generadores.salud.movimientos import Persona
from generadores.salud.plazas import Plaza

ESQUEMA_PERSONA = [
    ("CodigoPersona", pa.string()),
    ("IdServicio", pa.int8()),
    ("IdGrupo", pa.int8()),
    ("FechaIngreso", pa.date32()),
    ("FechaSalida", pa.date32()),
    ("IdMotivo", pa.int8()),
]
ESQUEMA_CONTRATO = [
    ("IdContrato", pa.int32()),
    ("CodigoPersona", pa.string()),
    ("IdTipoContrato", pa.int8()),
    ("FechaInicio", pa.date32()),
    ("FechaVencimiento", pa.date32()),
]
ESQUEMA_PLAZA = [
    ("IdPlaza", pa.int32()),
    ("IdServicio", pa.int8()),
    ("IdGrupo", pa.int8()),
    ("FechaApertura", pa.date32()),
    ("FechaCobertura", pa.date32()),
]
ESQUEMAS = {"persona": ESQUEMA_PERSONA, "contrato": ESQUEMA_CONTRATO, "plaza": ESQUEMA_PLAZA}
COLUMNAS_CARGA = [("FechaCarga", pa.date32()), ("NumeroFila", pa.int32())]


def construir_limpias(
    personas: list[Persona], contratos: list[Contrato], plazas: list[Plaza]
) -> dict[str, pa.Table]:
    """Arma las tres tablas sin errores, que son lo que la capa final tiene que reconstruir.

    Args:
        personas: en el orden de su código.
        contratos: historia de contratos.
        plazas: en el orden de su clave.

    Returns:
        ``persona``, ``contrato`` y ``plaza``.
    """
    filas = {
        "persona": [
            {
                "CodigoPersona": p.codigo,
                "IdServicio": p.servicio,
                "IdGrupo": p.grupo,
                "FechaIngreso": p.ingreso,
                "FechaSalida": p.salida,
                "IdMotivo": p.motivo,
            }
            for p in personas
        ],
        "contrato": [
            {
                "IdContrato": c.id,
                "CodigoPersona": c.codigo_persona,
                "IdTipoContrato": c.tipo,
                "FechaInicio": c.inicio,
                "FechaVencimiento": c.vencimiento,
            }
            for c in contratos
        ],
        "plaza": [
            {
                "IdPlaza": numero,
                "IdServicio": p.servicio,
                "IdGrupo": p.grupo,
                "FechaApertura": p.apertura,
                "FechaCobertura": p.cobertura,
            }
            for numero, p in enumerate(plazas, start=1)
        ],
    }
    return {
        nombre: pa.Table.from_pylist(filas[nombre], schema=pa.schema(ESQUEMAS[nombre]))
        for nombre in TABLAS
    }


def construir_origen(cargas: dict[date, Carga]) -> dict[str, pa.Table]:
    """Arma las tablas del origen, con todas las cargas juntas.

    Args:
        cargas: cada carga por su fecha, ya numerada.

    Returns:
        ``carga_persona``, ``carga_contrato`` y ``carga_plaza``.
    """
    return {
        f"carga_{nombre}": pa.Table.from_pylist(
            [fila for fecha in sorted(cargas) for fila in cargas[fecha][nombre]],
            schema=pa.schema(COLUMNAS_CARGA + ESQUEMAS[nombre]),
        )
        for nombre in TABLAS
    }


def construir_errores(errores: list[tuple[str, date, str, Fila]]) -> pa.Table:
    """Arma la lista de errores sembrados, que no viaja al origen.

    Args:
        errores: ``(regla, fecha, tabla, fila)`` de cada error, con la fila ya numerada.

    Returns:
        Una fila por error.
    """
    ordenados = sorted(errores, key=lambda e: (e[0], e[1], e[2], e[3]["NumeroFila"]))
    return pa.table(
        {
            "IdError": pa.array(range(1, len(ordenados) + 1), pa.int32()),
            "Regla": pa.array([e[0] for e in ordenados]),
            "FechaCarga": pa.array([e[1] for e in ordenados], pa.date32()),
            "Tabla": pa.array([e[2] for e in ordenados]),
            "NumeroFila": pa.array([e[3]["NumeroFila"] for e in ordenados], pa.int32()),
        }
    )
