"""Catálogo de cada variable: su ficha (D38), su texto por alumno (D10) y su clase (D36).

Entradas  : la codificación que UCI publica para el dataset 697, traducida al español.
Salidas   : por variable de la lista blanca, su etiqueta, su frase, su familia, el texto de la
            razón de un alumno y si el tutor puede atenderla.
"""

import math
from collections.abc import Mapping
from typing import NamedTuple

from ml.desercion.variables import LISTA_BLANCA


class Ficha(NamedTuple):
    """Lo que el reporte dice de una variable.

    Attributes:
        etiqueta: la nombra, sin sentido; va en los pesos.
        frase: dice en qué sentido sube el riesgo; va en el titular y las razones frecuentes (D48).
        familia: el grupo de variables al que pertenece.
    """

    etiqueta: str
    frase: str
    familia: str


AVANCE = "Avance del 1er semestre"
ECONOMICA = "Situación económica"
CONDICION = "Condición del alumno"
INGRESO = "Ingreso"
FAMILIA = "Familia"
ECONOMIA = "Economía del año de ingreso"

# En una variable nominal, la categoría del alumno es la de más riesgo.
VARIABLES = {
    "modo_postulacion": Ficha("Modo de ingreso", "modo de ingreso con más riesgo", INGRESO),
    "orden_postulacion": Ficha("Orden de postulación", "orden de postulación alto", INGRESO),
    "codigo_carrera": Ficha("Carrera", "carrera con más riesgo", INGRESO),
    "turno_diurno": Ficha("Turno", "turno diurno", INGRESO),
    "calificacion_previa": Ficha("Estudios previos", "estudios previos con más riesgo", INGRESO),
    "nota_calificacion_previa": Ficha(
        "Nota de estudios previos", "nota de estudios previos alta", INGRESO
    ),
    "escolaridad_madre": Ficha(
        "Escolaridad de la madre", "escolaridad de la madre con más riesgo", FAMILIA
    ),
    "escolaridad_padre": Ficha(
        "Escolaridad del padre", "escolaridad del padre con más riesgo", FAMILIA
    ),
    "ocupacion_madre": Ficha(
        "Ocupación de la madre", "ocupación de la madre con más riesgo", FAMILIA
    ),
    "ocupacion_padre": Ficha("Ocupación del padre", "ocupación del padre con más riesgo", FAMILIA),
    "nota_admision": Ficha("Nota de admisión", "nota de admisión baja", INGRESO),
    "desplazado": Ficha(
        "Desplazado de su lugar de origen", "desplazado de su lugar de origen", CONDICION
    ),
    "necesidades_especiales": Ficha(
        "Necesidades educativas especiales", "necesidades educativas especiales", CONDICION
    ),
    "deudor": Ficha("Deuda con la institución", "deuda con la institución", ECONOMICA),
    "pension_al_dia": Ficha("Pensión al día", "pensión no al día", ECONOMICA),
    "becario": Ficha("Beca", "sin beca", ECONOMICA),
    "edad_ingreso": Ficha("Edad al ingresar", "mayor edad al ingresar", INGRESO),
    "unidades_acreditadas_s1": Ficha(
        "Unidades acreditadas en el 1er semestre",
        "unidades acreditadas en el 1er semestre",
        AVANCE,
    ),
    "unidades_inscritas_s1": Ficha(
        "Unidades inscritas en el 1er semestre",
        "muchas unidades inscritas en el 1er semestre",
        AVANCE,
    ),
    "evaluaciones_s1": Ficha(
        "Evaluaciones en el 1er semestre", "pocas evaluaciones en el 1er semestre", AVANCE
    ),
    "unidades_aprobadas_s1": Ficha(
        "Unidades aprobadas en el 1er semestre",
        "pocas unidades aprobadas en el 1er semestre",
        AVANCE,
    ),
    "nota_s1": Ficha("Nota media del 1er semestre", "nota media baja en el 1er semestre", AVANCE),
    "unidades_sin_evaluacion_s1": Ficha(
        "Unidades sin evaluación en el 1er semestre",
        "unidades sin evaluación en el 1er semestre",
        AVANCE,
    ),
    "tasa_desempleo": Ficha(
        "Desempleo del año de ingreso", "desempleo alto en el año de ingreso", ECONOMIA
    ),
    "tasa_inflacion": Ficha(
        "Inflación del año de ingreso", "inflación baja en el año de ingreso", ECONOMIA
    ),
    "variacion_pib": Ficha("PIB del año de ingreso", "PIB alto en el año de ingreso", ECONOMIA),
}

# Lo que un tutor puede atender en una llamada: el avance del semestre, la situación económica y
# las condiciones del alumno. El resto es contexto: describe al alumno, pero no se cambia (D36).
ATENDIBLES = frozenset(
    {
        "unidades_aprobadas_s1",
        "unidades_inscritas_s1",
        "unidades_acreditadas_s1",
        "unidades_sin_evaluacion_s1",
        "evaluaciones_s1",
        "nota_s1",
        "pension_al_dia",
        "deudor",
        "becario",
        "desplazado",
        "necesidades_especiales",
    }
)

MODOS_POSTULACION = {
    1: "1ra fase, contingente general",
    2: "Ordenanza 612/93",
    5: "1ra fase, contingente especial de Azores",
    7: "titular de otro curso superior",
    10: "Ordenanza 854-B/99",
    15: "estudiante internacional",
    16: "1ra fase, contingente especial de Madeira",
    17: "2da fase, contingente general",
    18: "3ra fase, contingente general",
    26: "Ordenanza 533-A/99 b2, otro plan",
    27: "Ordenanza 533-A/99 b3, otra institución",
    39: "mayor de 23 años",
    42: "traslado",
    43: "cambio de carrera",
    44: "diploma de especialización tecnológica",
    51: "cambio de institución o carrera",
    53: "diploma de ciclo corto",
    57: "cambio de institución o carrera, internacional",
}
# Escolaridad de los padres y estudios previos comparten la codificación.
NIVELES_EDUCATIVOS = {
    1: "secundaria completa",
    2: "superior, bachillerato",
    3: "superior, licenciatura",
    4: "superior, maestría",
    5: "superior, doctorado",
    6: "superior sin terminar",
    9: "12.º año sin terminar",
    10: "11.º año sin terminar",
    11: "7.º año, plan antiguo",
    12: "otro, 11.º año",
    13: "2.º año de bachillerato complementario",
    14: "10.º año",
    15: "10.º año sin terminar",
    18: "curso general de comercio",
    19: "básica 3er ciclo (9.º a 11.º año)",
    20: "bachillerato complementario",
    22: "curso técnico profesional",
    25: "bachillerato complementario sin terminar",
    26: "7.º año",
    27: "2.º ciclo de secundaria general",
    29: "9.º año sin terminar",
    30: "8.º año",
    31: "curso general de administración y comercio",
    33: "curso complementario de contabilidad y administración",
    34: "desconocida",
    35: "no sabe leer ni escribir",
    36: "lee sin haber hecho el 4.º año",
    37: "básica 1er ciclo (4.º y 5.º año)",
    38: "básica 2do ciclo (6.º a 8.º año)",
    39: "especialización tecnológica",
    40: "superior, licenciatura de 1er ciclo",
    41: "estudios superiores especializados",
    42: "técnico superior profesional",
    43: "superior, maestría de 2do ciclo",
    44: "superior, doctorado de 3er ciclo",
}
OCUPACIONES = {
    0: "estudiante",
    1: "directivos y representantes del poder público",
    2: "especialistas de actividades intelectuales y científicas",
    3: "técnicos de nivel intermedio",
    4: "personal administrativo",
    5: "servicios personales, seguridad y ventas",
    6: "agricultores y trabajadores calificados del agro",
    7: "trabajadores calificados de industria y construcción",
    8: "operadores de máquinas y ensambladores",
    9: "trabajadores no calificados",
    10: "fuerzas armadas",
    90: "otra situación",
    99: "sin dato",
    101: "oficiales de las fuerzas armadas",
    102: "suboficiales de las fuerzas armadas",
    103: "otro personal de las fuerzas armadas",
    112: "directores administrativos y comerciales",
    114: "directores de hotelería, comercio y servicios",
    121: "especialistas en ciencias, matemáticas e ingeniería",
    122: "profesionales de la salud",
    123: "docentes",
    124: "especialistas en finanzas, contabilidad y administración",
    125: "especialistas en tecnologías de la información",
    131: "técnicos de ciencias e ingeniería",
    132: "técnicos de salud",
    134: "técnicos de servicios legales, sociales y culturales",
    135: "técnicos de tecnologías de la información",
    141: "oficinistas y secretarios",
    143: "operadores de datos, contabilidad y registros",
    144: "otro apoyo administrativo",
    151: "trabajadores de servicios personales",
    152: "vendedores",
    153: "cuidado de personas",
    154: "protección y seguridad",
    161: "agricultores orientados al mercado",
    163: "agricultores y pescadores de subsistencia",
    171: "construcción calificada, salvo electricistas",
    172: "metalurgia y metalmecánica",
    173: "artes gráficas, precisión y artesanía",
    174: "electricidad y electrónica",
    175: "alimentos, madera, confección y oficios",
    181: "operadores de instalaciones y máquinas fijas",
    182: "ensambladores",
    183: "conductores de vehículos y equipo móvil",
    191: "personal de limpieza",
    192: "no calificados de agro, pesca y bosques",
    193: "no calificados de minería, construcción e industria",
    194: "asistentes de preparación de comidas",
    195: "vendedores ambulantes y servicios en la calle",
}
CODIFICADAS = {
    "modo_postulacion": ("modo de ingreso", MODOS_POSTULACION),
    "calificacion_previa": ("estudios previos", NIVELES_EDUCATIVOS),
    "escolaridad_madre": ("escolaridad de la madre", NIVELES_EDUCATIVOS),
    "escolaridad_padre": ("escolaridad del padre", NIVELES_EDUCATIVOS),
    "ocupacion_madre": ("ocupación de la madre", OCUPACIONES),
    "ocupacion_padre": ("ocupación del padre", OCUPACIONES),
}
# Por variable binaria: el texto del 0 y el del 1.
BINARIAS = {
    "turno_diurno": ("turno nocturno", "turno diurno"),
    "desplazado": ("no registrado como desplazado", "registrado como desplazado"),
    "necesidades_especiales": (
        "sin necesidades educativas especiales",
        "con necesidades educativas especiales",
    ),
    "deudor": ("sin deudas con la institución", "registra deuda con la institución"),
    "pension_al_dia": ("pensión no al día", "pensión al día"),
    "becario": ("sin beca", "con beca"),
}
# UCI dice que el orden 0 es la primera opción y los datos no lo confirman: se muestra el valor.
NUMERICAS = {
    "orden_postulacion": "orden de postulación {:.0f}",
    "nota_calificacion_previa": "nota de estudios previos {}",
    "nota_admision": "nota de admisión {}",
    "edad_ingreso": "ingresó con {:.0f} años",
    "nota_s1": "nota media del 1er semestre {:.1f}",
    "tasa_desempleo": "desempleo del año de ingreso {:.1f} %",
    "tasa_inflacion": "inflación del año de ingreso {:.1f} %",
    "variacion_pib": "PIB del año de ingreso {}",
}
# Las que reciben la cifra ya escrita con la regla del reporte (D62).
CIFRAS_DEL_REPORTE = ("nota_calificacion_previa", "nota_admision", "variacion_pib")
# Desde este tamaño, ya redondeado a 1 decimal, una cifra va sin decimales.
DESDE_SIN_DECIMALES = 100
# Por variable de conteo: el texto en singular y en plural.
CONTEOS = {
    "unidades_acreditadas_s1": (
        "1 unidad acreditada en el 1er semestre",
        "{} unidades acreditadas en el 1er semestre",
    ),
    "unidades_inscritas_s1": (
        "inscribió 1 unidad en el 1er semestre",
        "inscribió {} unidades en el 1er semestre",
    ),
    "evaluaciones_s1": ("1 evaluación en el 1er semestre", "{} evaluaciones en el 1er semestre"),
    "unidades_sin_evaluacion_s1": (
        "1 unidad sin evaluación en el 1er semestre",
        "{} unidades sin evaluación en el 1er semestre",
    ),
}


def escribir_cifra(valor: float) -> str:
    """Escribe una cifra con 1 decimal por debajo de 100 y sin decimales desde 100.

    El corte se mide después de redondear, a la mitad hacia arriba, igual que ``formatear``
    del prototipo: 99.96 es «100» y 102.5 es «103».

    Args:
        valor: la cifra.

    Returns:
        El texto, con punto decimal.
    """
    # A 6 decimales primero: la suma binaria no debe decidir un empate.
    tamano = round(abs(valor), 6)
    con_decimal = math.floor(tamano * 10 + 0.5) / 10
    entera = con_decimal >= DESDE_SIN_DECIMALES
    texto = str(math.floor(tamano + 0.5)) if entera else f"{con_decimal:.1f}"
    return f"-{texto}" if valor < 0 and con_decimal != 0 else texto


def describir(variable: str, valores: Mapping, carreras: Mapping[int, str]) -> str:
    """Escribe la razón con el valor del alumno.

    Args:
        variable: nombre en ``stg_alumno``.
        valores: las columnas del alumno.
        carreras: nombre de cada carrera.

    Returns:
        El texto corto.

    Raises:
        KeyError: si la variable o su código no están en el catálogo.
    """
    valor = valores[variable]
    if variable in CODIFICADAS:
        nombre, etiquetas = CODIFICADAS[variable]
        return f"{nombre}: {etiquetas[int(valor)]}"
    if variable in BINARIAS:
        return BINARIAS[variable][int(valor)]
    if variable in NUMERICAS:
        cifra = escribir_cifra(valor) if variable in CIFRAS_DEL_REPORTE else valor
        return NUMERICAS[variable].format(cifra)
    if variable in CONTEOS:
        singular, plural = CONTEOS[variable]
        return singular if valor == 1 else plural.format(int(valor))
    if variable == "codigo_carrera":
        return f"carrera: {carreras[int(valor)]}"
    if variable == "unidades_aprobadas_s1":
        inscritas = int(valores["unidades_inscritas_s1"])
        # «aprobó 0 de 0» se lee como un error (D47).
        if inscritas == 0:
            return "no inscribió unidades en el 1er semestre"
        return f"aprobó {int(valor)} de {inscritas} unidades del 1er semestre"
    raise KeyError(f"Variable sin texto en el catálogo: {variable}")


def es_atendible(variable: str) -> bool:
    """Dice si el tutor puede atender la razón en una llamada (D36).

    Args:
        variable: nombre en ``stg_alumno``.

    Returns:
        True si es atendible; False si es contexto.

    Raises:
        KeyError: si la variable no está en la lista blanca.
    """
    if variable not in LISTA_BLANCA:
        raise KeyError(f"Variable fuera de la lista blanca: {variable}")
    return variable in ATENDIBLES
