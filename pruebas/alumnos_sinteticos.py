"""Genera alumnos ficticios con la forma de ``stg_alumno``, para probar el modelo sin datos.

Entradas  : la cantidad de alumnos, de abandonos y una semilla.
Salidas   : una tabla con las columnas que el modelo lee; el abandono depende de forma lineal de
            las unidades aprobadas, la pensión y la nota de admisión.
"""

import numpy as np
import pyarrow as pa

SEMILLA_SINTETICA = 7
# Los mismos totales que C3: con ellos la partición sintética cumple C5.
ALUMNOS = 4424
ABANDONOS = 1421
CARRERAS = {9500: "Enfermería", 9147: "Gestión", 9991: "Gestión"}


def crear_columnas(cantidad: int, azar: np.random.Generator) -> dict[str, np.ndarray]:
    """Sortea cada variable dentro de sus valores posibles.

    Args:
        cantidad: alumnos a crear.
        azar: generador con semilla.

    Returns:
        Cada columna por su nombre.
    """

    def elegir(valores: list, pesos: list | None = None) -> np.ndarray:
        return azar.choice(valores, size=cantidad, p=pesos)

    inscritas = azar.integers(0, 9, cantidad)
    return {
        "id_alumno": np.array([f"A{numero:04d}" for numero in range(1, cantidad + 1)]),
        "estado_civil": elegir([1, 2], [0.9, 0.1]),
        "modo_postulacion": elegir([1, 17, 39, 57], [0.5, 0.3, 0.198, 0.002]),
        "orden_postulacion": elegir([1, 2, 3]),
        "codigo_carrera": elegir(list(CARRERAS)),
        "turno_diurno": elegir([0, 1], [0.1, 0.9]),
        "calificacion_previa": elegir([1, 39]),
        "nota_calificacion_previa": azar.uniform(95, 190, cantidad).round(1),
        "nacionalidad": elegir([1, 41], [0.97, 0.03]),
        "escolaridad_madre": elegir([1, 37]),
        "escolaridad_padre": elegir([1, 37]),
        "ocupacion_madre": elegir([4, 9]),
        "ocupacion_padre": elegir([4, 9]),
        "nota_admision": azar.uniform(95, 190, cantidad).round(1),
        "desplazado": elegir([0, 1]),
        "necesidades_especiales": elegir([0, 1], [0.99, 0.01]),
        "deudor": elegir([0, 1], [0.88, 0.12]),
        "pension_al_dia": elegir([0, 1], [0.12, 0.88]),
        "genero": elegir([0, 1], [0.65, 0.35]),
        "becario": elegir([0, 1], [0.75, 0.25]),
        "edad_ingreso": azar.integers(17, 45, cantidad),
        "internacional": np.zeros(cantidad, dtype=np.int64),
        "unidades_acreditadas_s1": azar.integers(0, 3, cantidad),
        "unidades_inscritas_s1": inscritas,
        "evaluaciones_s1": azar.integers(0, 12, cantidad),
        "unidades_aprobadas_s1": azar.integers(0, inscritas + 1),
        "nota_s1": azar.uniform(0, 18, cantidad).round(2),
        "unidades_sin_evaluacion_s1": azar.integers(0, 2, cantidad),
        "nota_s2": azar.uniform(0, 18, cantidad).round(2),
        "tasa_desempleo": elegir([10.8, 12.4, 13.9]),
        "tasa_inflacion": elegir([-0.3, 1.4, 2.8]),
        "variacion_pib": elegir([-4.06, 1.74, 2.02]),
    }


def crear_alumnos(
    cantidad: int = ALUMNOS, abandonos: int = ABANDONOS, semilla: int = SEMILLA_SINTETICA
) -> pa.Table:
    """Crea la tabla de alumnos con la cantidad exacta de abandonos.

    Args:
        cantidad: alumnos.
        abandonos: cuántos abandonan.
        semilla: semilla del sorteo.

    Returns:
        La tabla, con ``situacion_final``.
    """
    azar = np.random.default_rng(semilla)
    columnas = crear_columnas(cantidad, azar)
    riesgo = (
        -0.5 * columnas["unidades_aprobadas_s1"]
        - 2.0 * columnas["pension_al_dia"]
        - 0.02 * columnas["nota_admision"]
        + azar.logistic(size=cantidad)
    )
    situacion = np.full(cantidad, "Graduate", dtype="<U8")
    situacion[np.argsort(-riesgo, kind="stable")[:abandonos]] = "Dropout"
    columnas["situacion_final"] = situacion
    return pa.table({nombre: pa.array(valores.tolist()) for nombre, valores in columnas.items()})
