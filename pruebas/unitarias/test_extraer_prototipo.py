"""Pruebas del extractor de cifras del prototipo.

Entradas  : ``herramientas.extraer_prototipo`` y una raíz temporal con una base DuckDB mínima.
Salidas   : una prueba por el archivo escrito, el cuadre que falla, cada puntero inválido y el
            redondeo.
"""

import json
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from herramientas.extraer_prototipo import (
    PunteroInvalidoError,
    cuadrar,
    leer_puntero,
    main,
    normalizar_valor,
)


def armar_raiz(raiz: Path, esperado: str) -> Path:
    (raiz / "datos").mkdir()
    with duckdb.connect(str(raiz / "datos" / "galeria.duckdb")) as conexion:
        conexion.execute(
            "CREATE TABLE hecho AS SELECT * FROM (VALUES ('a', 10.125::DECIMAL(18,4)),"
            " ('b', 2.5::DECIMAL(18,4))) AS t(Clave, Monto)"
        )
    consultas = raiz / "reportes" / "demo" / "diseno" / "prototipo" / "consultas"
    consultas.mkdir(parents=True)
    (consultas / "montos.sql").write_text(
        "SELECT Clave, Monto FROM hecho ORDER BY Clave", encoding="utf-8"
    )
    (raiz / "manifiesto.json").write_text(
        json.dumps({"semilla": 7, "totales": {"c01": {"valor": esperado, "decimales": 2}}}),
        encoding="utf-8",
    )
    cuadre = {
        "manifiesto": "manifiesto.json",
        "cifras": [
            {"cifra": "c01", "consulta": "montos", "donde": {"Clave": "a"}, "columna": "Monto"}
        ],
    }
    (consultas.parent / "cuadre.json").write_text(json.dumps(cuadre), encoding="utf-8")
    return consultas.parent


def test_escribe_las_filas_y_el_cuadre(tmp_path: Path):
    prototipo = armar_raiz(tmp_path, "10.13")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 0
    texto = (prototipo / "datos.json").read_bytes()
    datos = json.loads(texto)
    assert datos["consultas"]["montos"] == [
        {"Clave": "a", "Monto": 10.125},
        {"Clave": "b", "Monto": 2.5},
    ]
    assert datos["cuadre"] == [
        {"cifra": "c01", "esperado": "10.13", "obtenido": "10.13", "cuadra": True}
    ]
    assert datos["origen"] == {
        "manifiesto": "manifiesto.json",
        "semilla": 7,
        "totales": {"c01": "10.13"},
    }
    assert b"\r\n" not in texto


def test_dos_corridas_dan_los_mismos_bytes(tmp_path: Path):
    prototipo = armar_raiz(tmp_path, "10.13")
    main(["--reporte", "demo", "--raiz", str(tmp_path)])
    primera = (prototipo / "datos.json").read_bytes()
    main(["--reporte", "demo", "--raiz", str(tmp_path)])
    assert (prototipo / "datos.json").read_bytes() == primera


def test_una_cifra_distinta_sale_con_codigo_1(tmp_path: Path):
    prototipo = armar_raiz(tmp_path, "10.12")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 1
    datos = json.loads((prototipo / "datos.json").read_text(encoding="utf-8"))
    assert datos["cuadre"][0]["cuadra"] is False


def test_sin_base_de_dbt_falla_con_la_ruta(tmp_path: Path):
    with pytest.raises(FileNotFoundError, match="galeria.duckdb"):
        main(["--reporte", "demo", "--raiz", str(tmp_path)])


@pytest.mark.parametrize(
    ("puntero", "mensaje"),
    [
        ({"consulta": "otra", "columna": "Monto"}, "Consulta inexistente"),
        ({"consulta": "montos", "columna": "Monto"}, "2 filas"),
        ({"consulta": "montos", "donde": {"Clave": "z"}, "columna": "Monto"}, "0 filas"),
        ({"consulta": "montos", "donde": {"Clave": "a"}, "columna": "Saldo"}, "columna Saldo"),
    ],
)
def test_un_puntero_invalido_falla(puntero: dict, mensaje: str):
    consultas = {"montos": [{"Clave": "a", "Monto": 1.0}, {"Clave": "b", "Monto": 2.0}]}
    with pytest.raises(PunteroInvalidoError, match=mensaje):
        leer_puntero(consultas, puntero)


def test_una_cifra_fuera_del_manifiesto_falla():
    consultas = {"montos": [{"Monto": 1.0}]}
    punteros = [{"cifra": "c99", "consulta": "montos", "columna": "Monto"}]
    with pytest.raises(PunteroInvalidoError, match="c99"):
        cuadrar(consultas, punteros, {})


def test_el_redondeo_es_hacia_arriba_en_la_mitad():
    consultas = {"montos": [{"Monto": 41.265}]}
    punteros = [{"cifra": "c06", "consulta": "montos", "columna": "Monto"}]
    totales = {"c06": {"valor": "41.27", "decimales": 2}}
    assert cuadrar(consultas, punteros, totales)[0]["cuadra"] is True


def test_normaliza_decimales_y_respeta_el_resto():
    assert normalizar_valor(Decimal("1.1234567")) == 1.123457
    assert normalizar_valor(1 / 3) == 0.333333
    assert normalizar_valor(7) == 7
    assert normalizar_valor("a") == "a"
    assert normalizar_valor(None) is None
