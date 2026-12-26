"""Pruebas de la evaluación de la seguridad por servicio.

Entradas  : ``herramientas.evaluar_rls``, mediciones armadas a mano y ``qa/rls.json``.
Salidas   : una prueba por cada tipo de fuga o diferencia y una de la evidencia versionada.
"""

import json

from herramientas.armar_copia_interna import MODELO_INTERNO
from herramientas.cuadre_modelo import calcular_huella
from herramientas.evaluar_rls import (
    RUTA_EVIDENCIA,
    comparar_copias,
    listar_cuentas,
    listar_fallas,
    revisar_cifras,
    revisar_filas,
)

CUENTA = "jefatura.medicina@example.com"
TABLAS = ("Servicio", "Movimiento", "Dotacion", "Plaza", "Contrato")


def armar_filas(servicios: list[int], accesos: list[tuple[str, int]]) -> dict:
    filas = [
        {"Tabla": tabla, "IdServicio": servicio, "Cuenta": "", "Filas": 10 * servicio}
        for tabla in TABLAS
        for servicio in servicios
    ]
    filas += [
        {"Tabla": "Acceso", "IdServicio": servicio, "Cuenta": cuenta, "Filas": 1}
        for cuenta, servicio in accesos
    ]
    return {"filas": filas}


def armar_cifra(servicio: int | None, **valores: object) -> dict:
    return {"IdServicio": servicio, "EsTotal": servicio is None, **valores}


def armar_frases(servicio: int | None, salidas: int, servicios: str | None, tabla: str) -> dict:
    return armar_cifra(
        servicio, Salidas=salidas, SubtituloServicios=servicios, SubtituloTabla=tabla
    )


SIN_ROL = {
    "cifras": [
        armar_frases(1, 41, "La rotación más alta es la de UCI.", "Del hospital."),
        armar_frases(2, 20, "La rotación más alta es la de UCI.", "Del hospital."),
        armar_frases(None, 61, "La rotación más alta es la de UCI.", "Del hospital."),
    ]
}


def test_las_cuentas_empiezan_por_la_que_no_tiene_acceso():
    cuentas = listar_cuentas()
    assert next(iter(cuentas)) == "sin.acceso@example.com"
    assert cuentas["sin.acceso@example.com"] == []
    assert len(cuentas) == 13


def test_una_fila_de_otro_servicio_es_una_fuga():
    sin_rol = armar_filas([1, 2], [])
    medida = armar_filas([1, 2], [(CUENTA, 1)])
    motivos = revisar_filas(CUENTA, [1], medida, sin_rol)
    assert [motivo.split(":")[0] for motivo in motivos] == list(TABLAS)


def test_un_acceso_ajeno_es_una_fuga():
    sin_rol = armar_filas([1], [])
    medida = armar_filas([1], [(CUENTA, 1), ("rrhh@example.com", 1)])
    assert revisar_filas(CUENTA, [1], medida, sin_rol)[0].startswith("Acceso")


def test_una_jefatura_con_su_servicio_cumple():
    medida = {
        "cifras": [
            armar_frases(1, 41, None, "De Medicina."),
            armar_frases(None, 41, None, "De Medicina."),
        ]
    }
    assert revisar_cifras([1], medida, SIN_ROL) == []


def test_una_jefatura_que_lee_quien_rota_mas_es_una_diferencia():
    frase = "La rotación más alta es la de Medicina."
    medida = {
        "cifras": [
            armar_frases(1, 41, frase, "De Medicina."),
            armar_frases(None, 41, frase, "De Medicina."),
        ]
    }
    assert len(revisar_cifras([1], medida, SIN_ROL)) == 2


def test_una_cuenta_sin_acceso_con_cifras_es_una_diferencia():
    medida = {"cifras": [armar_frases(None, 61, None, "Ninguna.")]}
    assert revisar_cifras([], medida, SIN_ROL)[0].startswith("Sin acceso")


def test_una_cifra_distinta_entre_las_copias_se_reporta():
    medicion = {
        "cuadre": {
            "sin_rol": [{"Codigo": "c12", "Obtenido": 154.0}, {"Codigo": "c11", "Obtenido": 907}],
            "rrhh": [{"Codigo": "c12", "Obtenido": 153.0}, {"Codigo": "c11", "Obtenido": 907}],
        }
    }
    copias = comparar_copias(medicion)
    assert copias["distintas"] == ["c12"]
    assert listar_fallas({"cuentas": [], "copias": copias})


def test_la_evidencia_versionada_es_del_modelo_actual_y_cumple():
    evidencia = json.loads(RUTA_EVIDENCIA.read_text(encoding="utf-8"))
    assert evidencia["huella"] == calcular_huella(MODELO_INTERNO / "definition")
    assert [cuenta["cuenta"] for cuenta in evidencia["cuentas"]] == list(listar_cuentas())
    assert listar_fallas(evidencia) == []
