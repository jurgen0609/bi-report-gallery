"""Pruebas del extractor de cifras de referencia.

Entradas  : ``herramientas.extraer_referencia`` y una raíz temporal con una base DuckDB mínima.
Salidas   : una prueba por el archivo escrito, la corrida por turno, el cuadre que falla, las
            secciones del manifiesto, los manifiestos adicionales, la lectura desde Parquet, cada
            puntero inválido y el redondeo.
"""

import json
from decimal import Decimal
from pathlib import Path

import duckdb
import pytest

from herramientas.extraer_referencia import (
    PunteroInvalidoError,
    correr_por_turno,
    cuadrar,
    juntar_totales,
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
    consultas = raiz / "reportes" / "demo" / "qa" / "referencia" / "consultas"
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
    referencia = armar_raiz(tmp_path, "10.13")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 0
    texto = (referencia / "datos.json").read_bytes()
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
    referencia = armar_raiz(tmp_path, "10.13")
    main(["--reporte", "demo", "--raiz", str(tmp_path)])
    primera = (referencia / "datos.json").read_bytes()
    main(["--reporte", "demo", "--raiz", str(tmp_path)])
    assert (referencia / "datos.json").read_bytes() == primera


POR_TURNO = {
    "vista": "dim_turno",
    "catalogo": "memory",
    "columna": "IdTurno",
    "marca": "EsReferencia",
    "consultas": ["cortes"],
    "salida": "reportes/demo/qa/turnos.json",
}


def test_la_vista_sombra_corre_cada_turno_menos_el_de_referencia(tmp_path: Path):
    (tmp_path / "cortes.sql").write_text(
        "SELECT hec.Toneladas FROM hecho AS hec INNER JOIN dim_turno AS tur"
        " ON hec.IdTurno = tur.IdTurno WHERE tur.EsReferencia",
        encoding="utf-8",
    )
    (tmp_path / "otra.sql").write_text("SELECT 1 AS Uno", encoding="utf-8")
    with duckdb.connect() as conexion:
        conexion.execute(
            "CREATE TABLE dim_turno AS SELECT * FROM (VALUES (1, false), (2, false), (3, true))"
            " AS t(IdTurno, EsReferencia)"
        )
        conexion.execute(
            "CREATE TABLE hecho AS SELECT * FROM (VALUES (1, 10), (2, 20), (3, 30))"
            " AS t(IdTurno, Toneladas)"
        )
        consultas = correr_por_turno(conexion, tmp_path, POR_TURNO)
    assert consultas == {
        "cortes": [{"IdTurno": 1, "Toneladas": 10}, {"IdTurno": 2, "Toneladas": 20}]
    }
    assert list(consultas["cortes"][0]) == ["IdTurno", "Toneladas"]


def test_por_turno_escribe_su_salida_y_no_toca_datos_json(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.13")
    with duckdb.connect(str(tmp_path / "datos" / "galeria.duckdb")) as conexion:
        conexion.execute(
            "CREATE TABLE dim_turno AS SELECT * FROM (VALUES (1, false), (2, true))"
            " AS t(IdTurno, EsReferencia)"
        )
    (referencia / "consultas" / "cortes.sql").write_text(
        "SELECT IdTurno AS Turno FROM dim_turno WHERE EsReferencia", encoding="utf-8"
    )
    ruta = referencia / "cuadre.json"
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    configuracion["porTurno"] = {**POR_TURNO, "catalogo": "galeria"}
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path), "--por-turno"]) == 0
    texto = (tmp_path / "reportes" / "demo" / "qa" / "turnos.json").read_bytes()
    assert json.loads(texto) == {
        "consultas": {"cortes": [{"IdTurno": 1, "Turno": 1}]},
        "origen": {"base": "datos/galeria.duckdb", "turnos": 1},
    }
    assert b"\r\n" not in texto
    assert not (referencia / "datos.json").exists()


def test_una_cifra_distinta_sale_con_codigo_1(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.12")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 1
    datos = json.loads((referencia / "datos.json").read_text(encoding="utf-8"))
    assert datos["cuadre"][0]["cuadra"] is False


def test_sin_base_de_dbt_falla_con_la_ruta(tmp_path: Path):
    armar_raiz(tmp_path, "10.13")
    (tmp_path / "datos" / "galeria.duckdb").unlink()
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


def leer_de_parquet(raiz: Path, referencia: Path) -> None:
    ruta = referencia / "cuadre.json"
    cuadre = json.loads(ruta.read_text(encoding="utf-8")) | {"parquet": "datos/demo"}
    ruta.write_text(json.dumps(cuadre), encoding="utf-8")
    (raiz / "datos" / "galeria.duckdb").unlink()


def test_con_parquet_no_usa_la_base_de_dbt(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "7.25")
    leer_de_parquet(tmp_path, referencia)
    (tmp_path / "datos" / "demo").mkdir()
    duckdb.sql("SELECT 'a' AS Clave, 7.25::DECIMAL(18,4) AS Monto").write_parquet(
        str(tmp_path / "datos" / "demo" / "hecho.parquet")
    )
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 0
    datos = json.loads((referencia / "datos.json").read_text(encoding="utf-8"))
    assert datos["consultas"]["montos"] == [{"Clave": "a", "Monto": 7.25}]


def test_sin_parquet_falla_con_la_carpeta(tmp_path: Path):
    leer_de_parquet(tmp_path, armar_raiz(tmp_path, "10.13"))
    with pytest.raises(FileNotFoundError, match="datos/demo"):
        main(["--reporte", "demo", "--raiz", str(tmp_path)])


def test_una_cifra_fuera_del_manifiesto_falla():
    consultas = {"montos": [{"Monto": 1.0}]}
    punteros = [{"cifra": "c99", "consulta": "montos", "columna": "Monto"}]
    with pytest.raises(PunteroInvalidoError, match="c99"):
        cuadrar(consultas, punteros, {})


def agregar_seccion(raiz: Path, referencia: Path, secciones: list[str] | None) -> None:
    ruta_manifiesto = raiz / "manifiesto.json"
    manifiesto = json.loads(ruta_manifiesto.read_text(encoding="utf-8"))
    manifiesto["totales_comercial"] = {"c02": {"valor": "2.5", "decimales": 1}}
    ruta_manifiesto.write_text(json.dumps(manifiesto), encoding="utf-8")
    ruta_cuadre = referencia / "cuadre.json"
    cuadre = json.loads(ruta_cuadre.read_text(encoding="utf-8"))
    cuadre["cifras"].append(
        {"cifra": "c02", "consulta": "montos", "donde": {"Clave": "b"}, "columna": "Monto"}
    )
    if secciones is not None:
        cuadre["secciones"] = secciones
    ruta_cuadre.write_text(json.dumps(cuadre), encoding="utf-8")


def test_las_secciones_de_cuadre_json_se_juntan_en_el_cuadre_y_el_origen(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.13")
    agregar_seccion(tmp_path, referencia, ["totales", "totales_comercial"])
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 0
    datos = json.loads((referencia / "datos.json").read_text(encoding="utf-8"))
    assert [entrada["cifra"] for entrada in datos["cuadre"]] == ["c01", "c02"]
    assert all(entrada["cuadra"] for entrada in datos["cuadre"])
    assert datos["origen"]["totales"] == {"c01": "10.13", "c02": "2.5"}


def test_sin_secciones_solo_cuadra_los_totales(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.13")
    agregar_seccion(tmp_path, referencia, None)
    with pytest.raises(PunteroInvalidoError, match="c02"):
        main(["--reporte", "demo", "--raiz", str(tmp_path)])


@pytest.mark.parametrize(
    ("secciones", "mensaje"),
    [
        (["totales", "totales_otra"], "Sección inexistente en el manifiesto: totales_otra"),
        (
            ["totales", "totales_comercial"],
            r"repetidas en la sección totales_comercial: \['c01'\]",
        ),
    ],
)
def test_una_seccion_invalida_falla(secciones: list[str], mensaje: str):
    manifiesto = {
        "totales": {"c01": {"valor": "1", "decimales": 0}},
        "totales_comercial": {"c01": {"valor": "2", "decimales": 0}},
    }
    with pytest.raises(PunteroInvalidoError, match=mensaje):
        juntar_totales(manifiesto, secciones)


def agregar_adicional(raiz: Path, referencia: Path, codigo: str) -> None:
    (raiz / "modelo.json").write_text(
        json.dumps({"semilla": 9, "totales": {codigo: {"valor": "2.5", "decimales": 1}}}),
        encoding="utf-8",
    )
    ruta_cuadre = referencia / "cuadre.json"
    cuadre = json.loads(ruta_cuadre.read_text(encoding="utf-8"))
    cuadre["adicionales"] = [{"manifiesto": "modelo.json"}]
    cuadre["cifras"].append(
        {"cifra": codigo, "consulta": "montos", "donde": {"Clave": "b"}, "columna": "Monto"}
    )
    ruta_cuadre.write_text(json.dumps(cuadre), encoding="utf-8")


def test_los_manifiestos_adicionales_se_cuadran_y_se_citan_en_el_origen(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.13")
    agregar_adicional(tmp_path, referencia, "c02")
    assert main(["--reporte", "demo", "--raiz", str(tmp_path)]) == 0
    datos = json.loads((referencia / "datos.json").read_text(encoding="utf-8"))
    assert [entrada["cifra"] for entrada in datos["cuadre"]] == ["c01", "c02"]
    assert all(entrada["cuadra"] for entrada in datos["cuadre"])
    assert datos["origen"] == {
        "manifiesto": "manifiesto.json",
        "semilla": 7,
        "adicionales": ["modelo.json"],
        "totales": {"c01": "10.13", "c02": "2.5"},
    }


def test_una_cifra_repetida_entre_manifiestos_falla(tmp_path: Path):
    referencia = armar_raiz(tmp_path, "10.13")
    agregar_adicional(tmp_path, referencia, "c01")
    with pytest.raises(PunteroInvalidoError, match=r"repetidas en modelo.json: \['c01'\]"):
        main(["--reporte", "demo", "--raiz", str(tmp_path)])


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
