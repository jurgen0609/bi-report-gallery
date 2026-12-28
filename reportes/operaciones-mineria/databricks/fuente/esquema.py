"""Define el esquema de las tablas de gold: columnas, descripciones y claves.

Entradas  : el texto de ``docs/diccionario/mineria.md``, que tiene una sección por tabla con su
            descripción y una fila por columna.
Salidas   : la descripción y el esquema de cada tabla, para declararlos en Unity Catalog.
Ejecución : solo define funciones; las usan el pipeline de Databricks, sus tareas y las pruebas.
"""

import re
from typing import NamedTuple

# Clave primaria de cada tabla de gold, con las dimensiones antes que los hechos que las leen.
CLAVES = {
    "dim_categoria": ["IdCategoria"],
    "dim_causa": ["IdCausa"],
    "dim_destino": ["IdDestino"],
    "dim_equipo": ["IdEquipo"],
    "dim_hora": ["IdHora"],
    "dim_regla": ["IdRegla"],
    "dim_turno": ["IdTurno"],
    "hecho_plan_hora": ["IdTurno", "IdHora", "IdPala"],
    "hecho_ciclo": ["IdTurno", "IdEquipo", "FechaHoraInicioCarga"],
    "hecho_estado": ["IdTurno", "IdEquipo", "FechaHoraInicio"],
    "hecho_tiempo_hora": ["IdTurno", "IdHora", "IdEquipo", "IdCausa"],
    "hecho_estado_corte": ["IdTurno", "IdHora", "IdEquipo"],
    "hecho_accion": ["IdTurno", "IdHora", "IdEquipo", "IdRegla"],
}
# Dimensión a la que apunta cada columna, en las tablas que no son esa dimensión.
FORANEAS = {
    "IdCategoria": "dim_categoria",
    "IdCausa": "dim_causa",
    "IdDestino": "dim_destino",
    "IdEquipo": "dim_equipo",
    "IdPala": "dim_equipo",
    "IdHora": "dim_hora",
    "IdRegla": "dim_regla",
    "IdTurno": "dim_turno",
}
# El diccionario nombra los tipos como DuckDB.
TIPOS_SPARK = {"VARCHAR": "STRING", "TIMESTAMP": "TIMESTAMP_NTZ", "INTEGER": "INT"}

PATRON_SECCION = re.compile(r"^## `(?P<tabla>(?:dim|hecho)_\w+)`$")
PATRON_COLUMNA = re.compile(r"^\| `(?P<nombre>\w+)` \| `(?P<tipo>[^`]+)` \| (?P<texto>[^|]+) \|")
PATRON_ENLACE = re.compile(r"\[([^\]]*)\]\([^)]*\)")


class Columna(NamedTuple):
    """Una columna de gold con su tipo de Spark y su descripción."""

    nombre: str
    tipo: str
    descripcion: str


class Tabla(NamedTuple):
    """Una tabla de gold según el diccionario."""

    descripcion: str
    columnas: list[Columna]


def limpiar(texto: str) -> str:
    """Quita del Markdown los enlaces y las comillas de código."""
    return PATRON_ENLACE.sub(r"\1", texto).replace("`", "").strip()


def leer_diccionario(texto: str) -> dict[str, Tabla]:
    """Lee las secciones de tabla del diccionario.

    Args:
        texto: el diccionario completo.

    Returns:
        Cada tabla por su nombre.
    """
    tablas = {}
    for seccion in re.split(r"(?m)^(?=## )", texto):
        lineas = seccion.strip().splitlines()
        titulo = PATRON_SECCION.match(lineas[0]) if lineas else None
        if not titulo:
            continue
        parrafo = "\n".join(lineas[1:]).strip().split("\n\n")[0]
        # El enlace al modelo que la calcula no es parte de la descripción.
        descripcion = limpiar(" ".join(parrafo.split("Modelo:")[0].split()))
        columnas = [
            Columna(
                fila["nombre"],
                TIPOS_SPARK.get(fila["tipo"], fila["tipo"]),
                limpiar(fila["texto"]),
            )
            for linea in lineas
            if (fila := PATRON_COLUMNA.match(linea))
        ]
        tablas[titulo["tabla"]] = Tabla(descripcion, columnas)
    return tablas


def entrecomillar(texto: str) -> str:
    """Devuelve el texto como literal de SQL."""
    return "'" + texto.replace("\\", "\\\\").replace("'", "\\'") + "'"


def armar_ddl(nombre: str, tabla: Tabla, prefijo: str) -> str:
    """Arma el esquema de una tabla de gold con sus descripciones, su clave y sus referencias.

    Args:
        nombre: nombre de la tabla.
        tabla: su entrada del diccionario.
        prefijo: catálogo y esquema donde viven las dimensiones, como ``mina_dev.mineria``.

    Returns:
        Las columnas y restricciones, en el formato que acepta ``schema=``.
    """
    clave = CLAVES[nombre]
    partes = [
        f"{c.nombre} {c.tipo}{' NOT NULL' if c.nombre in clave else ''}"
        f" COMMENT {entrecomillar(c.descripcion)}"
        for c in tabla.columnas
    ]
    partes.append(f"CONSTRAINT pk_{nombre} PRIMARY KEY ({', '.join(clave)})")
    for columna, dimension in FORANEAS.items():
        if dimension != nombre and any(c.nombre == columna for c in tabla.columnas):
            partes.append(
                f"CONSTRAINT fk_{nombre}_{columna} FOREIGN KEY ({columna})"
                f" REFERENCES {prefijo}.{dimension} ({CLAVES[dimension][0]})"
            )
    return ", ".join(partes)
