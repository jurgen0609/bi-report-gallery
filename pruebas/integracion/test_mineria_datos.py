"""Comprueba, con los 27 turnos, que el origen limpio devuelve la simulación.

Entradas  : ``datos/mineria`` y ``datos/mineria/origen``, que deja ``construir_datos``.
Salidas   : una prueba por control de la spec, sección 11.
"""

from collections import Counter
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from generadores.mineria.referencia import reconstruir

DATOS = Path(__file__).resolve().parents[2] / "datos" / "mineria"
# Las cuentas fijas de la spec, sección 11.
ERRORES = {
    "repetida": 1_800,
    "tardia": 8_640,
    "desorden": 2_876,
    "equipo_desconocido": 720,
    "reloj": 600,
    "carga_imposible": 480,
    "ilegible": 250,
    "paradas_corregidas": 24,
    "aperturas_atrasadas": 12,
}


@pytest.fixture(scope="module")
def resultado() -> tuple[pa.Table, pa.Table, Counter]:
    return reconstruir(DATOS / "origen")


def test_detecta_cada_error_con_su_cuenta(resultado):
    cuentas = resultado[2]
    assert {nombre: cuentas[nombre] for nombre in ERRORES} == ERRORES


def test_las_lecturas_y_las_paradas_concilian(resultado):
    cuentas = resultado[2]
    cuarentena = sum(
        cuentas[m] for m in ("equipo_desconocido", "reloj", "carga_imposible", "ilegible")
    )
    assert cuentas["lecturas"] == 6_535_690
    assert cuentas["lecturas"] == cuentas["aceptadas"] + cuentas["repetida"] + cuarentena
    assert cuentas["aceptadas"] == cuentas["control"] == 6_531_840
    assert cuentas["mensajes_parada"] == 3_960
    assert cuentas["paradas"] == 1_968


def test_recupera_los_estados_de_la_simulacion(resultado):
    esperado = pq.read_table(DATOS / "estado.parquet")
    assert resultado[0].num_rows == 58_429
    assert resultado[0].to_pylist() == esperado.to_pylist()
    assert resultado[0].schema.equals(esperado.schema)


def test_recupera_los_ciclos_de_la_simulacion(resultado):
    esperado = pq.read_table(DATOS / "ciclo.parquet")
    assert resultado[1].num_rows == 9_641
    assert resultado[1].to_pylist() == esperado.to_pylist()
    assert resultado[1].schema.equals(esperado.schema)
