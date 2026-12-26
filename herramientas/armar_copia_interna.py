"""Genera la copia interna del modelo de Retención a partir de la copia pública.

Entradas  : el modelo ``pbip/retencion-salud.SemanticModel``.
Salidas   : ``fabric/sm_retencion_interna.SemanticModel``, el mismo modelo con origen en el
            Warehouse, la tabla Acceso y el rol «Lector por servicio».
Ejecución : ``.venv/Scripts/python -m herramientas.armar_copia_interna``; reejecutable. Con
            ``--prueba <carpeta>`` escribe ahí un PBIP con la seguridad y el origen en los
            Parquet, para probarlo en Desktop.
"""

import argparse
import logging
import re
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETA_PBIP = RAIZ / "reportes" / "retencion-salud" / "pbip"
NOMBRE_MODELO_PUBLICO = "retencion-salud.SemanticModel"
MODELO_INTERNO = (
    RAIZ / "reportes" / "retencion-salud" / "fabric" / "sm_retencion_interna.SemanticModel"
)
ROL = "Lector por servicio"
DOMINIO = "example.com"
# Una jefatura por servicio, en el orden de IdServicio.
JEFATURAS = (
    "medicina",
    "emergencia",
    "cirugia",
    "uci",
    "maternidad",
    "centro.quirurgico",
    "pediatria",
    "neonatologia",
    "oncologia",
    "consulta.externa",
)
# RRHH y la dirección de enfermería leen todos los servicios con el mismo rol.
CUENTAS_TRANSVERSALES = ("rrhh", "direccion.enfermeria")

PATRON_ORIGEN_PARQUET = re.compile(
    r"(?P<sangria>[\t ]+)Fuente = Parquet\.Document\("
    r'File\.Contents\(CarpetaGold & "\\(?P<tabla>\w+)\.parquet"\)\)'
)
PATRON_ENTRADA_PARQUET = re.compile(
    r"(?P<tabla>\w+)\.parquet, en la carpeta del parámetro CarpetaGold\."
)

PLATAFORMA = """{
  "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
  "metadata": {
    "type": "SemanticModel",
    "displayName": "sm_retencion_interna"
  },
  "config": {
    "version": "2.0",
    "logicalId": "6f0b2f0e-3b7a-4a54-9d3a-0f6b6f1c2a11"
  }
}
"""

# El servidor y la base quedan vacíos en el repo: se asignan en cada área de trabajo.
# E501: TMDL exige cada expresión en una línea.
PARAMETROS_WAREHOUSE = """/// Servidor SQL del Warehouse que tiene el esquema gold.
expression ServidorGold = "" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
\tlineageTag: 2a1c7e54-8d0b-4f57-9a53-5c0e1d8b4f21

\tannotation PBI_ResultType = Text

/// Nombre del Warehouse que tiene el esquema gold.
expression BaseGold = "" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]
\tlineageTag: 9b7d3f10-2c64-4e0e-8f2a-7a4c6e9d1b32

\tannotation PBI_ResultType = Text

"""  # noqa: E501

TABLA_ACCESO = """/// Propósito : servicios que lee cada cuenta, una fila por cuenta y servicio
table Acceso
\tisHidden
\tlineageTag: 4c8e2a91-5f3d-4b17-a6c0-d29b7e14f853

\tcolumn Cuenta
\t\tdataType: string
\t\tisHidden
\t\tisAvailableInMdx: false
\t\tlineageTag: 7d15b0c6-9a42-4e8f-b3d1-58f2c4a7e960
\t\tsummarizeBy: none
\t\tsourceColumn: Cuenta

\t\tannotation SummarizationSetBy = Automatic

\tcolumn IdServicio
\t\tdataType: int64
\t\tisHidden
\t\tformatString: 0
\t\tisAvailableInMdx: false
\t\tlineageTag: e3a96d28-1b7c-4d05-9f84-6c2e0b5a3d47
\t\tsummarizeBy: none
\t\tsourceColumn: IdServicio

\t\tannotation SummarizationSetBy = Automatic

\tpartition Acceso = m
\t\tmode: import
\t\tsource =
\t\t\t\t// Propósito : da las cuentas de ejemplo y los servicios que lee cada una.
\t\t\t\t// Entradas  : ninguna; las filas están aquí.
\t\t\t\t// Salidas   : la tabla Acceso del modelo.
\t\t\t\t// Ejecución : en cada actualización del modelo.
\t\t\t\tlet
\t\t\t\t    Fuente = #table(
\t\t\t\t        type table [Cuenta = text, IdServicio = Int64.Type],
\t\t\t\t        {{
{filas}
\t\t\t\t        }}
\t\t\t\t    )
\t\t\t\tin
\t\t\t\t    Fuente

\tannotation PBI_ResultType = Table

\tannotation BestPracticeAnalyzer_IgnoreRules = {{"RuleIDs":["ENSURE_TABLES_HAVE_RELATIONSHIPS"]}}

"""

# Excepciones del BPA: la spec pide una RLS dinámica y los miembros del rol se asignan en el
# servicio, no en el modelo.
EXCEPCION_DINAMICA = (
    "annotation BestPracticeAnalyzer_IgnoreRules = "
    '{"RuleIDs":["CHECK_IF_DYNAMIC_ROW_LEVEL_SECURITY_(RLS)_IS_NECESSARY"]}'
)
EXCEPCION_SIN_MIEMBROS = (
    'annotation BestPracticeAnalyzer_IgnoreRules = {"RuleIDs":["REMOVE_ROLES_WITH_NO_MEMBERS"]}'
)

# E501: TMDL exige cada filtro del rol en una línea.
DEFINICION_ROL = f"""/// Propósito : limita cada cuenta a sus servicios, según la tabla Acceso
role '{ROL}'
\tmodelPermission: read

\ttablePermission Servicio = Servicio[IdServicio] IN CALCULATETABLE( VALUES( Acceso[IdServicio] ), Acceso[Cuenta] = USERPRINCIPALNAME() )

\t\t{EXCEPCION_DINAMICA}

\ttablePermission Acceso = Acceso[Cuenta] = USERPRINCIPALNAME()

\t\t{EXCEPCION_DINAMICA}

\t{EXCEPCION_SIN_MIEMBROS}

"""  # noqa: E501

logger = logging.getLogger(__name__)


class OrigenSinCambiarError(Exception):
    """Una partición sigue leyendo de los Parquet después de cambiar el origen."""


def listar_accesos() -> list[tuple[str, int]]:
    """Arma las filas de la tabla Acceso.

    Returns:
        Un par de cuenta e IdServicio por cada servicio que lee la cuenta.
    """
    servicios = range(1, len(JEFATURAS) + 1)
    propios = [
        (f"jefatura.{jefatura}@{DOMINIO}", identificador)
        for identificador, jefatura in zip(servicios, JEFATURAS, strict=True)
    ]
    transversales = [
        (f"{cuenta}@{DOMINIO}", identificador)
        for cuenta in CUENTAS_TRANSVERSALES
        for identificador in servicios
    ]
    return propios + transversales


def leer_modelo(carpeta: Path) -> dict[str, str]:
    """Lee los archivos del modelo público que pasan a la copia.

    Args:
        carpeta: carpeta ``.SemanticModel`` de origen.

    Returns:
        El texto de cada archivo, con fin de línea LF, por su ruta relativa.
    """
    rutas = [carpeta / "definition.pbism", *sorted((carpeta / "definition").rglob("*.tmdl"))]
    return {
        ruta.relative_to(carpeta).as_posix(): ruta.read_text(encoding="utf-8-sig")
        for ruta in rutas
    }


def sumar_seguridad(archivos: dict[str, str]) -> None:
    """Agrega la tabla Acceso y el rol, y los declara en ``model.tmdl``.

    Args:
        archivos: el modelo, por ruta relativa; se modifica.
    """
    filas = ",\n".join(
        f'\t\t\t\t            {{"{cuenta}", {identificador}}}'
        for cuenta, identificador in listar_accesos()
    )
    archivos["definition/tables/Acceso.tmdl"] = TABLA_ACCESO.format(filas=filas)
    archivos[f"definition/roles/{ROL}.tmdl"] = DEFINICION_ROL

    modelo = archivos["definition/model.tmdl"].rstrip("\n")
    modelo = modelo.replace('"Medidas", ', '"Medidas", "Acceso", ')
    archivos["definition/model.tmdl"] = f"{modelo}\nref table Acceso\n\nref role '{ROL}'\n\n"


def cambiar_origen(archivos: dict[str, str]) -> None:
    """Cambia el origen de cada partición, de los Parquet al esquema gold del Warehouse.

    Args:
        archivos: el modelo, por ruta relativa; se modifica.

    Raises:
        OrigenSinCambiarError: si una tabla todavía nombra ``CarpetaGold``.
    """
    for ruta in [ruta for ruta in archivos if ruta.startswith("definition/tables/")]:
        texto = PATRON_ORIGEN_PARQUET.sub(
            r"\g<sangria>Origen = Sql.Database(ServidorGold, BaseGold),\n"
            r'\g<sangria>Fuente = Origen{[Schema = "gold", Item = "\g<tabla>"]}[Data]',
            archivos[ruta],
        )
        texto = PATRON_ENTRADA_PARQUET.sub(
            r"gold.\g<tabla>, en el Warehouse de los parámetros ServidorGold y BaseGold.", texto
        )
        if "CarpetaGold" in texto:
            raise OrigenSinCambiarError(f"No se pudo cambiar el origen de {ruta}")
        archivos[ruta] = texto

    archivos["definition/expressions.tmdl"] = PARAMETROS_WAREHOUSE
    archivos["definition/model.tmdl"] = archivos["definition/model.tmdl"].replace(
        '"CarpetaGold"', '"ServidorGold", "BaseGold"'
    )


def armar_modelo(origen: Path, en_warehouse: bool = True) -> dict[str, str]:
    """Arma la copia interna en memoria.

    Args:
        origen: carpeta ``.SemanticModel`` del modelo público.
        en_warehouse: si es False, las particiones siguen leyendo los Parquet.

    Returns:
        El texto de cada archivo de la copia, por su ruta relativa.
    """
    archivos = leer_modelo(origen)
    sumar_seguridad(archivos)
    if en_warehouse:
        cambiar_origen(archivos)
    archivos[".platform"] = PLATAFORMA
    return archivos


def escribir_modelo(archivos: dict[str, str], destino: Path) -> None:
    """Escribe el modelo y quita las definiciones que ya no corresponden.

    Args:
        archivos: el texto de cada archivo, por su ruta relativa.
        destino: carpeta ``.SemanticModel`` que se reescribe.
    """
    shutil.rmtree(destino / "definition", ignore_errors=True)
    for relativa, texto in archivos.items():
        ruta = destino / relativa
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(texto.encode("utf-8"))


def armar_pbip_prueba(destino: Path) -> None:
    """Copia el PBIP público a una carpeta y le pone el modelo con la seguridad.

    Args:
        destino: carpeta del PBIP de prueba; no puede estar dentro del repo.

    Raises:
        ValueError: si la carpeta está dentro del repo.
    """
    if destino.resolve().is_relative_to(RAIZ):
        raise ValueError(f"El PBIP de prueba va fuera del repo: {destino.as_posix()}")
    shutil.copytree(
        CARPETA_PBIP, destino, ignore=shutil.ignore_patterns(".pbi"), dirs_exist_ok=True
    )
    modelo = armar_modelo(CARPETA_PBIP / NOMBRE_MODELO_PUBLICO, en_warehouse=False)
    escribir_modelo(modelo, destino / NOMBRE_MODELO_PUBLICO)


def main(argumentos: list[str] | None = None) -> int:
    """Punto de entrada: escribe la copia interna o el PBIP de prueba.

    Args:
        argumentos: argumentos de la línea de comandos; por defecto, los del proceso.

    Returns:
        0 al escribir.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prueba", type=Path, help="carpeta fuera del repo para probar la RLS")
    opciones = parser.parse_args(argumentos)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if opciones.prueba:
        armar_pbip_prueba(opciones.prueba)
        logger.info("Escrito el PBIP de prueba en %s", opciones.prueba.as_posix())
    else:
        archivos = armar_modelo(CARPETA_PBIP / NOMBRE_MODELO_PUBLICO)
        escribir_modelo(archivos, MODELO_INTERNO)
        logger.info("Escritos %d archivos en %s", len(archivos), MODELO_INTERNO.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
