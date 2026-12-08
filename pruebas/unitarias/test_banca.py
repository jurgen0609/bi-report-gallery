"""Pruebas del sector banca: metas de la spec, días hábiles, repartos y determinismo.

Entradas  : ``generadores.banca``, ``generadores.comun`` y una carpeta temporal.
Salidas   : una prueba por garantía.
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest

from generadores.banca.__main__ import RUTA_MANIFIESTO, generar
from generadores.banca.calibracion import (
    a_unidades,
    cargar_calibracion,
    derivar_metas,
)
from generadores.banca.dimensiones import (
    construir_fechas,
    construir_red,
    listar_dias_habiles,
)
from generadores.comun.azar import repartir_a_la_mayor
from generadores.comun.salida import armar_decimal, leer_unidades

CALIBRACION = cargar_calibracion()
SEMILLA = CALIBRACION.datos["sector"]["semilla"]


@pytest.fixture(scope="module")
def corrida(tmp_path_factory: pytest.TempPathFactory) -> Path:
    carpeta = tmp_path_factory.mktemp("banca")
    generar(SEMILLA, carpeta, carpeta / "manifiesto.json")
    return carpeta


def leer_totales(carpeta: Path) -> dict:
    return json.loads((carpeta / "manifiesto.json").read_text(encoding="utf-8"))["totales"]


def test_las_metas_son_las_cifras_de_la_spec():
    metas = derivar_metas(CALIBRACION)
    assert metas.utilidad_ene_set_2026 == a_unidades("1237.61")
    assert metas.utilidad_ene_set_2025 == a_unidades("1067.41")
    assert metas.utilidad_2025 == a_unidades("1414.71")
    assert metas.colocaciones_corte == a_unidades("39716.97")
    assert metas.atrasada_corte == a_unidades("1096.19")
    assert metas.patrimonio_apertura == a_unidades("7809.08")
    assert metas.dividendo_2025 == a_unidades("523.79")
    assert metas.dividendo_2026 == a_unidades("707.36")


def test_un_monto_con_mas_precision_que_una_unidad_se_rechaza():
    with pytest.raises(ValueError, match="Monto inválido"):
        a_unidades("1.00001")


def test_los_dias_habiles_excluyen_fines_de_semana_y_feriados():
    julio_2025 = listar_dias_habiles(CALIBRACION)[7]
    assert len(julio_2025) == 20
    assert {20250723, 20250728, 20250729, 20250705}.isdisjoint(julio_2025)


def test_el_calendario_empieza_en_la_apertura_del_patrimonio():
    fechas = construir_fechas(CALIBRACION)
    assert fechas["Fecha"][0].as_py() == date(2024, 12, 1)
    assert fechas["Fecha"][-1].as_py() == date(2026, 12, 31)


def test_la_red_tiene_1200_ejecutivos_y_lima_pesa_el_60_por_ciento():
    red = construir_red(CALIBRACION, SEMILLA)
    claves = np.unique(np.concatenate([e[1:].ravel() for e in red.ejecutivos]))
    assert claves.tolist() == list(range(1, 1201))
    # Las 72 primeras agencias son las de las tres zonas de Lima.
    assert red.peso_agencia[1:73].sum() == pytest.approx(0.60)


@pytest.mark.parametrize(
    ("total", "pesos", "esperado"),
    [(100, [1, 1, 1], [34, 33, 33]), (10, [1, 2, 1], [2, 6, 2]), (-7, [1, 2], [-2, -5])],
)
def test_el_residuo_va_a_la_parte_mas_grande(total, pesos, esperado):
    assert repartir_a_la_mayor(total, np.array(pesos, dtype=float)).tolist() == esperado


@pytest.mark.parametrize("pesos", [[0, 0], [1, -1], []])
def test_un_reparto_sin_pesos_validos_se_rechaza(pesos):
    with pytest.raises(ValueError, match="Reparto inválido"):
        repartir_a_la_mayor(5, np.array(pesos, dtype=float))


def test_el_decimal_armado_conserva_signo_y_escala():
    columna = armar_decimal(np.array([12_376_100, -5, 0]), 18, 4)
    assert columna.to_pylist() == [Decimal("1237.6100"), Decimal("-0.0005"), Decimal("0.0000")]
    assert leer_unidades(columna.slice(1)).tolist() == [-5, 0]


def test_el_manifiesto_versionado_esta_al_dia(corrida: Path):
    nuevo = (corrida / "manifiesto.json").read_bytes()
    assert nuevo == RUTA_MANIFIESTO.read_bytes().replace(b"\r\n", b"\n")


def test_otra_semilla_cambia_las_filas_pero_no_las_cifras_firmadas(corrida: Path, tmp_path: Path):
    generar(SEMILLA + 1, tmp_path, tmp_path / "manifiesto.json")
    base, otra = leer_totales(corrida), leer_totales(tmp_path)
    firmadas = [codigo for codigo in base if codigo[:3] in {f"c{n:02d}" for n in range(1, 10)}]
    assert {c: base[c] for c in firmadas} == {c: otra[c] for c in firmadas}
    assert (corrida / "desembolso.parquet").read_bytes() != (
        tmp_path / "desembolso.parquet"
    ).read_bytes()
