"""Deriva la historia de contratos de cada persona: 6 meses, 12 de renovación e indeterminado.

Entradas  : las personas y los plazos de los parámetros.
Salidas   : un contrato por versión; el origen reescribe la fila y conserva su clave.
"""

from dataclasses import dataclass
from datetime import date

from generadores.salud.dimensiones import ID_INDETERMINADO, ID_PLAZO_FIJO
from generadores.salud.movimientos import Persona
from generadores.salud.parametros import Parametros
from generadores.salud.reglas import UN_DIA, sumar_meses


@dataclass(frozen=True)
class Contrato:
    """Una versión del contrato de una persona.

    Attributes:
        id: clave de la fila en el origen, una por persona.
        codigo_persona: a quién pertenece.
        tipo: clave del tipo de contrato.
        inicio: primer día.
        vencimiento: fin pactado; vacío si es indeterminado.
    """

    id: int
    codigo_persona: str
    tipo: int
    inicio: date
    vencimiento: date | None


def listar_versiones(parametros: Parametros, id_contrato: int, persona: Persona) -> list[Contrato]:
    """Lista las versiones del contrato de una persona dentro de la historia.

    Solo entran las que empiezan antes de la salida y del corte, y siguen vigentes en la apertura
    o empiezan después.

    Args:
        parametros: los parámetros.
        id_contrato: clave de la fila.
        persona: la persona.

    Returns:
        Las versiones en orden de inicio.
    """
    plazos = parametros["contrato"]
    primero = plazos["meses_primero"]
    segundo = primero + plazos["meses_renovacion"]
    tramos = (
        (ID_PLAZO_FIJO, 0, primero),
        (ID_PLAZO_FIJO, primero, segundo),
        (ID_INDETERMINADO, segundo, None),
    )
    corte = parametros["sector"]["corte"]
    apertura = parametros["sector"]["apertura"]
    ultimo = min(persona.salida or corte, corte)
    versiones = []
    for tipo, desde, hasta in tramos:
        inicio = sumar_meses(persona.ingreso, desde)
        vencimiento = None if hasta is None else sumar_meses(persona.ingreso, hasta) - UN_DIA
        if inicio > ultimo or (vencimiento is not None and vencimiento < apertura):
            continue
        versiones.append(Contrato(id_contrato, persona.codigo, tipo, inicio, vencimiento))
    return versiones


def construir_contratos(parametros: Parametros, personas: list[Persona]) -> list[Contrato]:
    """Arma la historia de contratos de todas las personas.

    Args:
        parametros: los parámetros.
        personas: en el orden de su código.

    Returns:
        Las versiones, por persona e inicio.
    """
    return [
        contrato
        for posicion, persona in enumerate(personas, start=1)
        for contrato in listar_versiones(parametros, posicion, persona)
    ]
