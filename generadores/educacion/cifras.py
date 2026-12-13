"""Calcula las cifras de control C2, C3, C4, C8 y C9 desde el raw de UCI 697.

Entradas  : la tabla raw, con los encabezados de UCI.
Salidas   : cada cifra por su código, en filas, columnas o alumnos.
"""

from collections import Counter, defaultdict
from collections.abc import Iterator

import pyarrow as pa

COLUMNA_CARRERA = "Course"
# El encabezado de UCI termina en un tabulador.
COLUMNA_TURNO = "Daytime/evening attendance\t"
CODIGO_PORTUGUESA = 1
CODIGO_SOLTERO = 1
EDAD_TRAMO_MENOR = 19
EDAD_TRAMO_MEDIO = 24


def etiquetar(alumno: dict) -> Iterator[str]:
    """Da los códigos de cifra en los que cuenta un alumno.

    Args:
        alumno: una fila del raw.

    Yields:
        Un código por cada conteo que incluye al alumno.
    """
    yield "c02_filas"
    yield f"c03_{alumno['Target'].lower()}"
    yield "c03_abandona" if alumno["Target"] == "Dropout" else "c03_no_abandona"
    yield f"c04_carrera_{alumno[COLUMNA_CARRERA]}"
    yield from etiquetar_regla(alumno)
    yield from etiquetar_grupos(alumno)


def etiquetar_regla(alumno: dict) -> Iterator[str]:
    """Da los códigos de la regla simple (D8) en los que cuenta un alumno.

    Args:
        alumno: una fila del raw.

    Yields:
        Los códigos ``c08_``.
    """
    inscritas = alumno["Curricular units 1st sem (enrolled)"]
    aprobadas = alumno["Curricular units 1st sem (approved)"]
    # Con 0 unidades inscritas la razón vale 0: cuenta como menos de la mitad.
    es_bajo_mitad = inscritas == 0 or 2 * aprobadas < inscritas
    es_pension_atrasada = alumno["Tuition fees up to date"] == 0
    if es_bajo_mitad or es_pension_atrasada:
        yield "c08_marcados"
    if es_bajo_mitad:
        yield "c08_bajo_mitad"
    if inscritas == 0:
        yield "c08_sin_unidades"
    if es_pension_atrasada:
        yield "c08_pension_atrasada"
    if es_bajo_mitad and es_pension_atrasada:
        yield "c08_ambas"


def etiquetar_grupos(alumno: dict) -> Iterator[str]:
    """Da los códigos de los grupos (D11) en los que cuenta un alumno.

    Args:
        alumno: una fila del raw.

    Yields:
        Un código ``c09_`` por rasgo.
    """
    edad = alumno["Age at enrollment"]
    if edad <= EDAD_TRAMO_MENOR:
        tramo = "19_o_menos"
    else:
        tramo = "20_a_24" if edad <= EDAD_TRAMO_MEDIO else "25_o_mas"
    yield f"c09_edad_{tramo}"
    yield "c09_genero_mujer" if alumno["Gender"] == 0 else "c09_genero_hombre"
    es_portuguesa = alumno["Nacionality"] == CODIGO_PORTUGUESA
    yield "c09_nacionalidad_portuguesa" if es_portuguesa else "c09_nacionalidad_otra"
    yield "c09_internacional_si" if alumno["International"] else "c09_internacional_no"
    es_soltero = alumno["Marital status"] == CODIGO_SOLTERO
    yield "c09_estado_civil_soltero" if es_soltero else "c09_estado_civil_otro"
    yield "c09_beca_si" if alumno["Scholarship holder"] else "c09_beca_no"


def calcular_cifras(alumnos: pa.Table, columnas_origen: int) -> dict[str, int]:
    """Calcula las cifras de control del raw.

    Args:
        alumnos: la tabla raw.
        columnas_origen: columnas que trae el archivo de UCI.

    Returns:
        Cada cifra por su código.
    """
    conteos: Counter[str] = Counter()
    turnos: dict[int, set[int]] = defaultdict(set)
    distintos = 0
    for alumno in alumnos.to_pylist():
        conteos.update(etiquetar(alumno))
        turnos[alumno[COLUMNA_CARRERA]].add(alumno[COLUMNA_TURNO])
        es_extranjero = alumno["Nacionality"] != CODIGO_PORTUGUESA
        distintos += int(bool(alumno["International"]) != es_extranjero)
    return {
        **conteos,
        "c02_columnas": columnas_origen,
        "c04_carreras": len(turnos),
        "c04_carreras_con_dos_turnos": sum(len(valores) > 1 for valores in turnos.values()),
        "c09_internacional_distinto_de_nacionalidad": distintos,
    }
