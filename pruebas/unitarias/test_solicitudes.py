"""Pruebas de las reglas del embudo de solicitudes: plazos, arranque y acompañantes.

Entradas  : ``generadores.banca.solicitudes`` y la calibración.
Salidas   : una prueba por regla de la spec de Comercial.
"""

import numpy as np
import pytest

from generadores.banca.calibracion import cargar_calibracion
from generadores.banca.solicitudes import (
    DESISTIDA,
    RECHAZADA,
    SIN_DESEMBOLSO,
    construir_dias_habiles,
    contar_acompanantes,
    sortear_plazos,
)
from generadores.comun.azar import crear_azar

CALIBRACION = cargar_calibracion()
DIAS = construir_dias_habiles(CALIBRACION)
EMPRESAS, MYPE, CONSUMO, HIPOTECARIO = CALIBRACION.datos["solicitud"]["producto"]


def test_el_eje_de_dias_habiles_empieza_el_2_de_diciembre_de_2024():
    assert DIAS.claves[0] == 20241202
    assert DIAS.claves[DIAS.corte] == 20260930
    assert DIAS.claves[DIAS.inicio_2026] == 20260102


def test_ningun_ingreso_cae_antes_del_primer_dia_habil():
    # Posiciones cercanas al arranque, donde los plazos de Hipotecario no siempre caben.
    desembolso = np.repeat(np.arange(20, 60), 200)
    plazo, respuesta = sortear_plazos(
        crear_azar(1, "prueba"), HIPOTECARIO, DIAS.inicio_2026, desembolso
    )
    assert (desembolso - plazo - respuesta).min() >= 0
    assert (plazo.min(), plazo.max()) == (10, 40)
    assert (respuesta.min(), respuesta.max()) == (5, 20)


def test_una_operacion_que_no_cabe_ni_con_los_minimos_se_rechaza():
    with pytest.raises(ValueError, match="Plazos inválidos en Hipotecario"):
        sortear_plazos(crear_azar(1, "prueba"), HIPOTECARIO, DIAS.inicio_2026, np.array([14]))


@pytest.mark.parametrize(("parametros", "anio"), [(MYPE, 2025), (CONSUMO, 2026)])
def test_las_acompanantes_cumplen_las_tasas_de_su_anio(parametros, anio):
    convertidas = 100_000
    cantidades = contar_acompanantes(convertidas, parametros, anio)
    aprobadas = convertidas + cantidades[SIN_DESEMBOLSO]
    decididas = aprobadas + cantidades[RECHAZADA]
    ingresadas = decididas + cantidades[DESISTIDA]
    assert convertidas / aprobadas == pytest.approx(parametros["conversion"] / 100, abs=1e-4)
    assert aprobadas / decididas == pytest.approx(
        parametros["aprobacion"][anio - 2025] / 100, abs=1e-4
    )
    assert cantidades[DESISTIDA] / ingresadas == pytest.approx(
        parametros["desistidas"] / 100, abs=1e-4
    )
