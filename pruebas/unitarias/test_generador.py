"""Pruebas de la base común de los generadores: determinismo, reparto, calendario y manifiesto.

Entradas  : ``generadores.comun``, el sector de muestra y una carpeta temporal.
Salidas   : una prueba por garantía.
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from generadores.comun.azar import crear_azar, repartir_entero
from generadores.comun.calendario import construir_calendario
from generadores.comun.salida import Tabla, escribir_sector, ordenar_por_clave
from generadores.muestra.__main__ import RUTA_MANIFIESTO, SEMILLA, generar


def generar_en(carpeta: Path, semilla: int = SEMILLA) -> dict[str, bytes]:
    generar(semilla, carpeta, carpeta / "manifiesto.json")
    return {ruta.name: ruta.read_bytes() for ruta in carpeta.iterdir()}


def test_dos_corridas_dan_los_mismos_bytes(tmp_path: Path):
    assert generar_en(tmp_path / "a") == generar_en(tmp_path / "b")


def test_otra_semilla_cambia_la_huella(tmp_path: Path):
    a = generar_en(tmp_path / "a")
    b = generar_en(tmp_path / "b", SEMILLA + 1)
    assert a["venta.parquet"] != b["venta.parquet"]
    # El calendario no usa azar.
    assert a["calendario.parquet"] == b["calendario.parquet"]


def test_el_manifiesto_versionado_esta_al_dia(tmp_path: Path):
    generar_en(tmp_path)
    nuevo = (tmp_path / "manifiesto.json").read_bytes()
    assert nuevo == RUTA_MANIFIESTO.read_bytes().replace(b"\r\n", b"\n")


def test_los_totales_del_manifiesto_salen_de_las_filas_escritas(tmp_path: Path):
    generar_en(tmp_path)
    totales = json.loads((tmp_path / "manifiesto.json").read_text(encoding="utf-8"))["totales"]
    montos = pq.read_table(tmp_path / "venta.parquet")["MontoVenta"].to_pylist()
    assert totales["cantidad_ventas"] == {"valor": str(len(montos)), "decimales": 0}
    assert totales["monto_ventas"] == {"valor": str(sum(montos, Decimal(0))), "decimales": 2}


def test_cada_flujo_es_independiente_y_estable():
    primero = crear_azar(1, "a").integers(0, 10**9, 5).tolist()
    assert crear_azar(1, "a").integers(0, 10**9, 5).tolist() == primero
    assert crear_azar(1, "b").integers(0, 10**9, 5).tolist() != primero


@pytest.mark.parametrize(
    ("total", "pesos", "esperado"),
    [(10, [1, 1, 1], [4, 3, 3]), (100, [0.5, 0.3, 0.2], [50, 30, 20]), (0, [1, 2], [0, 0])],
)
def test_el_reparto_suma_exacto(total, pesos, esperado):
    assert repartir_entero(total, pesos) == esperado


@pytest.mark.parametrize(("total", "pesos"), [(-1, [1]), (5, [0, 0]), (5, [2, -1])])
def test_un_reparto_imposible_se_rechaza(total, pesos):
    with pytest.raises(ValueError, match="Reparto inválido"):
        repartir_entero(total, pesos)


def test_el_calendario_cubre_el_rango_con_su_clave():
    calendario = construir_calendario(date(2026, 2, 27), date(2026, 3, 1))
    assert calendario["IdFecha"].to_pylist() == [20260227, 20260228, 20260301]
    assert calendario["NombreDia"].to_pylist() == ["Viernes", "Sábado", "Domingo"]


def test_un_rango_invertido_se_rechaza():
    with pytest.raises(ValueError, match="Rango inválido"):
        construir_calendario(date(2026, 2, 2), date(2026, 2, 1))


def test_la_salida_va_ordenada_por_la_clave(tmp_path: Path):
    desordenada = Tabla("t", pa.table({"Id": [3, 1, 2]}), ["Id"])
    escribir_sector("x", 1, [desordenada], {}, tmp_path, tmp_path / "m.json")
    assert pq.read_table(tmp_path / "t.parquet")["Id"].to_pylist() == [1, 2, 3]


def test_una_clave_repetida_se_rechaza():
    with pytest.raises(ValueError, match="Clave inválida en t"):
        ordenar_por_clave(Tabla("t", pa.table({"Id": [1, 1]}), ["Id"]))
