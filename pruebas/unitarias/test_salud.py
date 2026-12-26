"""Pruebas del generador de salud: historia, contratos, plazas, cargas y determinismo.

Entradas  : ``generadores.salud`` y una carpeta temporal.
Salidas   : una prueba por garantía.
"""

from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from generadores.salud.__main__ import generar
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
