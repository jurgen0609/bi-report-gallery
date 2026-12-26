"""Pruebas del generador de salud: historia, contratos, plazas, cargas y determinismo.

Entradas  : ``generadores.salud`` y una carpeta temporal.
Salidas   : una prueba por garantía.
"""

import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from generadores.salud.__main__ import RUTA_MANIFIESTO, generar
from generadores.salud.calidad import COLUMNAS_TECNICAS, revisar_cargas
from generadores.salud.cifras import evaluar_rangos
from generadores.salud.parametros import cargar_parametros
from generadores.salud.reglas import esta_vigente

PARAMETROS = cargar_parametros()
SEMILLA = PARAMETROS["sector"]["semilla"]
CORTE = PARAMETROS["sector"]["corte"]
APERTURA = PARAMETROS["sector"]["apertura"]


@pytest.fixture(scope="module")
def corrida(tmp_path_factory: pytest.TempPathFactory) -> Path:
    carpeta = tmp_path_factory.mktemp("salud")
    generar(SEMILLA, carpeta, carpeta / "manifiesto.json")
    return carpeta


def leer(carpeta: Path, tabla: str) -> list[dict]:
    return pq.read_table(carpeta / f"{tabla}.parquet").to_pylist()


@pytest.fixture(scope="module")
def cifras(corrida: Path) -> dict[str, Decimal]:
    manifiesto = json.loads((corrida / "manifiesto.json").read_text(encoding="utf-8"))
    return {codigo: Decimal(c["valor"]) for codigo, c in manifiesto["totales"].items()}


def test_las_cifras_de_igualdad_no_tienen_descuadres(cifras: dict):
    descuadres = {codigo: valor for codigo, valor in cifras.items() if "descuadres" in codigo}
    assert descuadres == {
        "c01_dotacion_descuadres": 0,
        "c02_motivos_tramos_descuadres": 0,
        "c04_permanencia_descuadres": 0,
        "c05_plazas_descuadres": 0,
        "c06_contratos_descuadres": 0,
    }
    assert sum(codigo.startswith("c03_rotacion") for codigo in cifras) == 21


def test_el_costo_por_salida_es_el_de_la_spec(cifras: dict):
    assert cifras["c07_costo_salida_enfermera"] == 9_525
    assert cifras["c07_costo_salida_tecnico"] == 4_044


def test_las_cifras_de_rango_caen_en_su_rango(cifras: dict):
    assert evaluar_rangos(cifras, PARAMETROS) == []


def test_las_reglas_detectan_los_errores_y_reconstruyen_los_datos_limpios(corrida: Path):
    revision = revisar_cargas(
        PARAMETROS,
        leer(corrida, "carga_persona"),
        leer(corrida, "carga_contrato"),
        leer(corrida, "carga_plaza"),
    )
    assert revision.detectados == {
        f"R{n}": PARAMETROS["errores"][f"r{n}"] for n in (1, 2, 3, 4, 5, 7, 8)
    }
    assert revision.cuarentena[CORTE] == 0

    def sin_tecnicas(filas: dict) -> list[dict]:
        return [
            {k: v for k, v in filas[clave].items() if k not in COLUMNAS_TECNICAS}
            for clave in sorted(filas)
        ]

    assert sin_tecnicas(revision.personas) == leer(corrida, "persona")
    assert sin_tecnicas(revision.contratos) == leer(corrida, "contrato")
    assert sin_tecnicas(revision.plazas) == leer(corrida, "plaza")


def test_la_apertura_tiene_la_dotacion_y_las_plazas_de_los_parametros(corrida: Path):
    hospital = PARAMETROS["hospital"]
    vigentes = [
        p
        for p in leer(corrida, "persona")
        if esta_vigente(p["FechaIngreso"], p["FechaSalida"], APERTURA)
    ]
    abiertas = [c for c in leer(corrida, "carga_plaza") if c["FechaCarga"] == APERTURA]
    assert len(vigentes) == hospital["dotacion_apertura"]
    assert len(abiertas) == hospital["plazas_abiertas_apertura"]
    assert all(plaza["FechaCobertura"] is None for plaza in abiertas)


def test_cada_ingreso_desde_la_apertura_cubre_una_sola_plaza(corrida: Path):
    ingresos = Counter(
        (p["IdServicio"], p["IdGrupo"], p["FechaIngreso"])
        for p in leer(corrida, "persona")
        if p["FechaIngreso"] > APERTURA
    )
    coberturas = Counter(
        (p["IdServicio"], p["IdGrupo"], p["FechaCobertura"])
        for p in leer(corrida, "plaza")
        if p["FechaCobertura"] is not None
    )
    assert ingresos == coberturas


def test_cada_salida_abre_una_plaza_el_mismo_dia(corrida: Path):
    salidas = Counter(
        (p["IdServicio"], p["IdGrupo"], p["FechaSalida"])
        for p in leer(corrida, "persona")
        if p["FechaSalida"] is not None
    )
    aperturas = Counter(
        (p["IdServicio"], p["IdGrupo"], p["FechaApertura"]) for p in leer(corrida, "plaza")
    )
    assert not salidas - aperturas
    ampliaciones = PARAMETROS["hospital"]["ampliaciones"]
    iniciales = PARAMETROS["hospital"]["plazas_abiertas_apertura"]
    assert sum(aperturas.values()) == sum(salidas.values()) + ampliaciones + iniciales


def test_los_contratos_de_una_persona_son_contiguos_y_la_salida_por_no_renovar_cae_al_vencer(
    corrida: Path,
):
    versiones: dict[str, list[dict]] = defaultdict(list)
    for contrato in leer(corrida, "contrato"):
        versiones[contrato["CodigoPersona"]].append(contrato)
    for filas in versiones.values():
        for anterior, siguiente in zip(filas, filas[1:], strict=False):
            assert (siguiente["FechaInicio"] - anterior["FechaVencimiento"]).days == 1
    for persona in leer(corrida, "persona"):
        if persona["IdMotivo"] == 4:
            ultimo = versiones[persona["CodigoPersona"]][-1]
            assert ultimo["FechaVencimiento"] == persona["FechaSalida"]


def test_la_carga_del_corte_no_lleva_errores_y_los_bloqueantes_no_se_acumulan(corrida: Path):
    errores = leer(corrida, "error")
    maximo = PARAMETROS["errores"]["maximo_bloqueantes_por_carga"]
    bloqueantes = Counter(
        e["FechaCarga"] for e in errores if e["Regla"] in ("R2", "R3", "R4", "R5")
    )
    assert max(e["FechaCarga"] for e in errores) <= PARAMETROS["sector"]["ultima_carga_con_error"]
    assert max(bloqueantes.values()) <= maximo
    assert Counter(e["Regla"] for e in errores) == {
        f"R{n}": PARAMETROS["errores"][f"r{n}"] for n in (1, 2, 3, 4, 5, 7, 8)
    }


def test_la_misma_semilla_da_los_mismos_bytes(corrida: Path, tmp_path: Path):
    generar(SEMILLA, tmp_path, tmp_path / "manifiesto.json")
    nuevo = (tmp_path / "manifiesto.json").read_bytes()
    assert nuevo == (corrida / "manifiesto.json").read_bytes()


def test_el_manifiesto_versionado_esta_al_dia(corrida: Path):
    nuevo = (corrida / "manifiesto.json").read_bytes()
    assert nuevo == RUTA_MANIFIESTO.read_bytes().replace(b"\r\n", b"\n")
