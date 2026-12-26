"""Aplica las reglas de calidad R1 a R5, R7 y R8 a las cargas y reconstruye los datos limpios.

Es la referencia en Python de lo que la capa silver hace en Fabric: aparta las filas con error,
conserva la última versión aceptada de cada clave y arma la historia de contratos.

Entradas  : las filas de ``carga_persona``, ``carga_contrato`` y ``carga_plaza``.
Salidas   : las filas detectadas por regla y las tablas reconstruidas.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from generadores.salud.parametros import Parametros

COLUMNAS_TECNICAS = ("FechaCarga", "NumeroFila")

type Fila = dict


@dataclass
class Revision:
    """Resultado de revisar las cargas en orden.

    Attributes:
        parametros: los parámetros.
        detectados: filas por regla.
        cuarentena: filas apartadas por carga.
        personas: última fila aceptada por código.
        contratos: versiones aceptadas por ``(IdContrato, FechaInicio)``.
        plazas: última fila aceptada por ``IdPlaza``.
    """

    parametros: Parametros
    detectados: Counter = field(default_factory=Counter)
    cuarentena: Counter = field(default_factory=Counter)
    personas: dict[str, Fila] = field(default_factory=dict)
    contratos: dict[tuple[int, date], Fila] = field(default_factory=dict)
    plazas: dict[int, Fila] = field(default_factory=dict)
    versiones: dict[str, list[Fila]] = field(default_factory=lambda: defaultdict(list))

    def apartar(self, regla: str, fecha: date) -> None:
        """Manda una fila a cuarentena.

        Args:
            regla: regla que la detecta.
            fecha: la carga.
        """
        self.detectados[regla] += 1
        self.cuarentena[fecha] += 1


def quitar_repetidas(revision: Revision, filas: list[Fila]) -> list[Fila]:
    """R1: quita las copias exactas y las cuenta.

    Args:
        revision: estado de la revisión.
        filas: filas de una tabla en una carga.

    Returns:
        Las filas distintas, en su orden.
    """
    vistas: dict[tuple, Fila] = {}
    for fila in filas:
        clave = tuple(v for k, v in fila.items() if k not in COLUMNAS_TECNICAS)
        if clave in vistas:
            revision.detectados["R1"] += 1
        else:
            vistas[clave] = fila
    return list(vistas.values())


def revisar_personas(revision: Revision, fecha: date, filas: list[Fila]) -> None:
    """Aplica R2, R3, R7 y R8 a las personas de una carga.

    Args:
        revision: estado de la revisión.
        fecha: la carga.
        filas: filas sin repetidas.
    """
    motivos = len(revision.parametros["motivo"])
    for fila in filas:
        if None in (fila["IdServicio"], fila["IdGrupo"], fila["FechaIngreso"]):
            revision.apartar("R2", fecha)
            continue
        salida = fila["FechaSalida"]
        if salida is not None and not fila["FechaIngreso"] <= salida <= fecha:
            revision.apartar("R3", fecha)
            continue
        aceptada = {**fila}
        if aceptada["IdMotivo"] is not None and not 1 <= aceptada["IdMotivo"] <= motivos:
            revision.detectados["R8"] += 1
            # El último motivo del catálogo es «No declarado».
            aceptada["IdMotivo"] = motivos
        anterior = revision.personas.get(aceptada["CodigoPersona"])
        if anterior and anterior["IdServicio"] != aceptada["IdServicio"]:
            revision.detectados["R7"] += 1
            aceptada["IdServicio"] = anterior["IdServicio"]
        revision.personas[aceptada["CodigoPersona"]] = aceptada


def se_cruzan(primero: Fila, segundo: Fila) -> bool:
    """Indica si dos contratos tienen algún día en común.

    Args:
        primero: un contrato.
        segundo: otro contrato.

    Returns:
        Verdadero si se cruzan; un vencimiento vacío no tiene fin.
    """
    fin_primero = primero["FechaVencimiento"] or date.max
    fin_segundo = segundo["FechaVencimiento"] or date.max
    return primero["FechaInicio"] <= fin_segundo and segundo["FechaInicio"] <= fin_primero


def revisar_contratos(revision: Revision, fecha: date, filas: list[Fila], planilla: set) -> None:
    """Aplica R4 y R5 a los contratos de una carga.

    Args:
        revision: estado de la revisión.
        fecha: la carga.
        filas: filas sin repetidas.
        planilla: códigos de persona de la carga.
    """
    for fila in sorted(filas, key=lambda f: (f["FechaInicio"], f["IdContrato"])):
        codigo = fila["CodigoPersona"]
        if codigo not in planilla:
            revision.apartar("R4", fecha)
            continue
        previas = revision.versiones[codigo]
        if any(p["IdContrato"] != fila["IdContrato"] and se_cruzan(p, fila) for p in previas):
            revision.apartar("R5", fecha)
            continue
        clave = (fila["IdContrato"], fila["FechaInicio"])
        if clave not in revision.contratos:
            previas.append(fila)
        revision.contratos[clave] = fila


def revisar_cargas(
    parametros: Parametros,
    personas: list[Fila],
    contratos: list[Fila],
    plazas: list[Fila],
) -> Revision:
    """Revisa todas las cargas en orden de fecha.

    Args:
        parametros: los parámetros.
        personas: filas de ``carga_persona``.
        contratos: filas de ``carga_contrato``.
        plazas: filas de ``carga_plaza``.

    Returns:
        Lo detectado y lo reconstruido.
    """
    revision = Revision(parametros)
    cargas: dict[date, dict[str, list[Fila]]] = defaultdict(lambda: defaultdict(list))
    for tabla, filas in (("persona", personas), ("contrato", contratos), ("plaza", plazas)):
        for fila in filas:
            cargas[fila["FechaCarga"]][tabla].append(fila)
    for fecha in sorted(cargas):
        limpias = {t: quitar_repetidas(revision, filas) for t, filas in cargas[fecha].items()}
        planilla = {f["CodigoPersona"] for f in limpias["persona"]}
        revisar_personas(revision, fecha, limpias["persona"])
        revisar_contratos(revision, fecha, limpias["contrato"], planilla)
        for fila in limpias["plaza"]:
            revision.plazas[fila["IdPlaza"]] = fila
    return revision
