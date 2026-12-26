"""Prueba las reglas de fecha de la sección 5 de la spec de retención.

Entradas  : ``generadores.salud.reglas``.
Salidas   : una prueba por regla, con sus bordes.
"""

from datetime import date

import pytest

from generadores.salud import reglas


@pytest.mark.parametrize(
    ("fecha", "meses", "esperada"),
    [
        (date(2025, 1, 15), 1, date(2025, 2, 15)),
        (date(2025, 1, 31), 1, date(2025, 2, 28)),
        (date(2024, 1, 31), 1, date(2024, 2, 29)),
        (date(2025, 8, 31), 6, date(2026, 2, 28)),
        (date(2025, 11, 30), 3, date(2026, 2, 28)),
        (date(2026, 9, 30), -12, date(2025, 9, 30)),
    ],
)
def test_sumar_meses_conserva_el_dia_o_toma_el_ultimo(fecha: date, meses: int, esperada: date):
    assert reglas.sumar_meses(fecha, meses) == esperada


def test_quien_sale_el_dia_del_corte_ya_no_cuenta():
    ingreso, corte = date(2025, 3, 1), date(2026, 9, 30)
    assert reglas.esta_vigente(ingreso, None, corte)
    assert reglas.esta_vigente(ingreso, date(2026, 10, 1), corte)
    assert not reglas.esta_vigente(ingreso, corte, corte)
    assert reglas.esta_vigente(corte, None, corte)
    assert not reglas.esta_vigente(date(2026, 10, 1), None, corte)


def test_sigue_al_mes_solo_si_sale_despues_del_borde():
    ingreso = date(2025, 1, 31)
    assert reglas.sigue_al_mes(ingreso, None, 12)
    assert not reglas.sigue_al_mes(ingreso, date(2025, 2, 28), 1)
    assert reglas.sigue_al_mes(ingreso, date(2025, 3, 1), 1)
    assert reglas.sigue_al_mes(ingreso, date(2025, 2, 1), 0)


@pytest.mark.parametrize(
    ("salida", "tramo"),
    [
        (date(2023, 4, 15), 1),
        (date(2023, 4, 16), 2),
        (date(2024, 1, 15), 2),
        (date(2024, 1, 16), 3),
        (date(2026, 1, 15), 3),
        (date(2026, 1, 16), 4),
    ],
)
def test_los_tramos_de_antiguedad_incluyen_su_borde(salida: date, tramo: int):
    assert reglas.ubicar_tramo(date(2023, 1, 15), salida) == tramo


def test_los_dos_primeros_tramos_son_quienes_no_siguen_al_mes_12():
    ingreso = date(2025, 2, 28)
    for salida in (date(2025, 5, 28), date(2026, 2, 28), date(2026, 3, 1)):
        primero_o_segundo = reglas.ubicar_tramo(ingreso, salida) <= 2
        assert primero_o_segundo != reglas.sigue_al_mes(ingreso, salida, 12)


def test_el_contrato_incluye_sus_dos_extremos_y_la_salida_lo_corta():
    inicio, vencimiento = date(2026, 1, 10), date(2026, 7, 9)
    fin = reglas.calcular_fin_efectivo(vencimiento, date(2026, 5, 1))
    assert fin == date(2026, 5, 1)
    assert reglas.calcular_fin_efectivo(None, None) is None
    assert reglas.calcular_fin_efectivo(vencimiento, None) == vencimiento
    assert reglas.es_contrato_vigente(inicio, fin, inicio)
    assert reglas.es_contrato_vigente(inicio, fin, fin)
    assert not reglas.es_contrato_vigente(inicio, fin, date(2026, 5, 2))
    assert reglas.es_contrato_vigente(inicio, None, date(2030, 1, 1))


def test_la_plaza_se_cierra_el_dia_de_la_cobertura():
    apertura, cobertura = date(2026, 8, 1), date(2026, 9, 30)
    assert reglas.esta_abierta(apertura, None, cobertura)
    assert reglas.esta_abierta(apertura, cobertura, date(2026, 9, 29))
    assert not reglas.esta_abierta(apertura, cobertura, cobertura)
    assert not reglas.esta_abierta(apertura, None, date(2026, 7, 31))


@pytest.mark.parametrize(
    ("cierre", "primer_dia", "antes"),
    [
        (date(2026, 9, 30), date(2025, 10, 1), date(2025, 9, 30)),
        (date(2025, 2, 28), date(2024, 3, 1), date(2024, 2, 29)),
    ],
)
def test_la_ventana_son_los_12_meses_que_terminan_en_el_cierre(
    cierre: date, primer_dia: date, antes: date
):
    assert reglas.esta_en_ventana(primer_dia, cierre)
    assert reglas.esta_en_ventana(cierre, cierre)
    assert not reglas.esta_en_ventana(antes, cierre)
    assert not reglas.esta_en_ventana(None, cierre)


def test_los_cierres_de_la_historia_son_57_fines_de_mes():
    cierres = reglas.listar_cierres(date(2022, 1, 1), date(2026, 9, 30))
    assert len(cierres) == 57
    assert cierres[0] == date(2022, 1, 31)
    assert cierres[-1] == date(2026, 9, 30)
