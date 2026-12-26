"""Pruebas de la lectura del esquema del gold.

Entradas  : ``herramientas.introspectar_gold`` y un Parquet temporal.
Salidas   : una prueba por el mapa de tipos, por cada rechazo y por el archivo escrito.
"""

import datetime
import json
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from herramientas.introspectar_gold import TipoSinMapaError, introspectar, main


def escribir_parquet(ruta: Path, columnas: dict[str, pa.Array]) -> None:
    pq.write_table(pa.table(columnas), ruta)


def test_cada_tipo_sale_con_su_data_type(tmp_path: Path):
    escribir_parquet(
        tmp_path / "hecho.parquet",
        {
            "Entero": pa.array([1], pa.int32()),
            "Corto": pa.array([1], pa.int16()),
            "Monto": pa.array([Decimal("1.50")], pa.decimal128(12, 2)),
            "Tasa": pa.array([Decimal("0.123456")], pa.decimal128(12, 6)),
            "Razon": pa.array([0.5], pa.float64()),
            "Fecha": pa.array([datetime.date(2026, 1, 1)], pa.date32()),
            "Momento": pa.array([datetime.datetime(2026, 1, 1, 8)], pa.timestamp("us")),
            "Nombre": pa.array(["a"], pa.string()),
            "EsActivo": pa.array([True], pa.bool_()),
        },
    )
    columnas = introspectar(tmp_path)["tablas"]["hecho"]
    assert [(c["nombre"], c["dataType"]) for c in columnas] == [
        ("Entero", "int64"),
        ("Corto", "int64"),
        ("Monto", "decimal"),
        ("Tasa", "double"),
        ("Razon", "double"),
        ("Fecha", "dateTime"),
        ("Momento", "dateTime"),
        ("Nombre", "string"),
        ("EsActivo", "boolean"),
    ]


def test_un_tipo_sin_mapa_falla_con_la_columna(tmp_path: Path):
    escribir_parquet(tmp_path / "hecho.parquet", {"Bytes": pa.array([b"a"], pa.binary())})
    with pytest.raises(TipoSinMapaError, match=r"hecho\.Bytes: BLOB"):
        introspectar(tmp_path)


def test_una_carpeta_sin_parquet_falla(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="No hay archivos"):
        introspectar(tmp_path)


def test_el_json_queda_en_lf_con_una_tabla_por_archivo(tmp_path: Path):
    escribir_parquet(tmp_path / "dim_b.parquet", {"Id": pa.array([1], pa.int64())})
    escribir_parquet(tmp_path / "dim_a.parquet", {"Id": pa.array([1], pa.int64())})
    salida = tmp_path / "modelo" / "columnas.json"
    assert main(["--carpeta", str(tmp_path), "--salida", str(salida)]) == 0
    assert b"\r" not in salida.read_bytes()
    assert list(json.loads(salida.read_text(encoding="utf-8"))["tablas"]) == ["dim_a", "dim_b"]


def test_la_tabla_omitida_no_entra_ni_se_lee(tmp_path: Path):
    # Fabric exporta una tabla vacía sin tipos: se omite antes de leerla.
    escribir_parquet(tmp_path / "aviso.parquet", {"Regla": pa.nulls(0)})
    escribir_parquet(tmp_path / "dim_a.parquet", {"Id": pa.array([1], pa.int64())})
    assert list(introspectar(tmp_path, ["aviso"])["tablas"]) == ["dim_a"]
