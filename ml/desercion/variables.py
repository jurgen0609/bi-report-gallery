"""Define la lista blanca de variables conocidas al corte y la guarda que la hace cumplir.

Entradas  : ninguna; los nombres son los de las columnas de ``stg_alumno``.
Salidas   : las 26 variables del modelo, las 23 del de sensibilidad y las nominales.
"""

from collections.abc import Sequence

# El orden es el de la sección 7 de la spec: en ese orden entran a la preparación (D25).
LISTA_BLANCA = (
    "modo_postulacion",
    "orden_postulacion",
    "codigo_carrera",
    "turno_diurno",
    "calificacion_previa",
    "nota_calificacion_previa",
    "escolaridad_madre",
    "escolaridad_padre",
    "ocupacion_madre",
    "ocupacion_padre",
    "nota_admision",
    "desplazado",
    "necesidades_especiales",
    "deudor",
    "pension_al_dia",
    "becario",
    "edad_ingreso",
    "unidades_acreditadas_s1",
    "unidades_inscritas_s1",
    "evaluaciones_s1",
    "unidades_aprobadas_s1",
    "nota_s1",
    "unidades_sin_evaluacion_s1",
    "tasa_desempleo",
    "tasa_inflacion",
    "variacion_pib",
)
# UCI no dice cuándo se miden: el modelo de sensibilidad las quita (D1).
AMBIGUAS = ("deudor", "pension_al_dia", "becario")
LISTA_SENSIBILIDAD = tuple(variable for variable in LISTA_BLANCA if variable not in AMBIGUAS)
NOMINALES = frozenset(
    {
        "modo_postulacion",
        "codigo_carrera",
        "calificacion_previa",
        "escolaridad_madre",
        "escolaridad_padre",
        "ocupacion_madre",
        "ocupacion_padre",
    }
)


class FugaError(ValueError):
    """Se pidió entrenar con una columna que no está en la lista blanca."""


def exigir_lista_blanca(variables: Sequence[str]) -> None:
    """Exige que toda variable que entra al modelo esté en la lista blanca.

    Args:
        variables: columnas que se le van a dar al modelo.

    Raises:
        FugaError: si alguna no está en ``LISTA_BLANCA``.
    """
    ajenas = [variable for variable in variables if variable not in LISTA_BLANCA]
    if ajenas:
        raise FugaError(f"Variables inválidas en el modelo: {', '.join(ajenas)}")
