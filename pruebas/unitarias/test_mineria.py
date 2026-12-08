"""Pruebas del sector minería: plan, estados, guion, puestos cedidos y determinismo.

Entradas  : ``generadores.mineria`` y una carpeta temporal.
Salidas   : una prueba por garantía.
"""

import json
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from generadores.mineria import dimensiones as dim
from generadores.mineria.__main__ import RUTA_MANIFIESTO, generar
from generadores.mineria.eventos import Ventana
from generadores.mineria.parametros import a_decimas, cargar_parametros
from generadores.mineria.simulacion import ResultadoTurno, SimulacionTurno

PARAMETROS = cargar_parametros()
SEMILLA = PARAMETROS["sector"]["semilla"]
MINUTOS_TURNO = PARAMETROS["sector"]["minutos_turno"]
CORTE = timedelta(hours=7)
CHANCADORA = "Chancadora primaria"


@pytest.fixture(scope="module")
def corrida(tmp_path_factory: pytest.TempPathFactory) -> Path:
    carpeta = tmp_path_factory.mktemp("mineria")
    generar(SEMILLA, carpeta, carpeta / "manifiesto.json")
    return carpeta


@pytest.fixture(scope="module")
def totales(corrida: Path) -> dict[str, Decimal]:
    manifiesto = json.loads((corrida / "manifiesto.json").read_text(encoding="utf-8"))
    return {codigo: Decimal(c["valor"]) for codigo, c in manifiesto["totales"].items()}


def leer(carpeta: Path, tabla: str) -> list[dict]:
    return pq.read_table(carpeta / f"{tabla}.parquet").to_pylist()


def agrupar_estados(carpeta: Path) -> dict[tuple[int, str], list[dict]]:
    codigos = {e["IdEquipo"]: e["CodigoEquipo"] for e in leer(carpeta, "equipo")}
    causas = {c["IdCausa"]: c["NombreCausa"] for c in leer(carpeta, "causa")}
    grupos: dict[tuple[int, str], list[dict]] = defaultdict(list)
    for estado in leer(carpeta, "estado"):
        estado["Causa"] = causas[estado["IdCausa"]]
        grupos[estado["IdTurno"], codigos[estado["IdEquipo"]]].append(estado)
    for filas in grupos.values():
        filas.sort(key=lambda e: e["FechaHoraInicio"])
    return grupos


def test_el_plan_y_el_calendario_son_los_de_la_spec(corrida: Path, totales: dict):
    esperado = {
        "c01_plan_turno_t": 76_800,
        "c01_plan_turno_p01_t": 19_200,
        "c02_plan_corte_t": 44_800,
        "c02_plan_corte_p01_t": 11_200,
        "c03_calendario_periodo_min": 544_320,
        "c04_plan_periodo_t": 2_073_600,
    }
    assert {codigo: totales[codigo] for codigo in esperado} == esperado
    assert len(leer(corrida, "plan_hora")) == 1_296


def test_los_estados_de_cada_equipo_no_se_cruzan_y_cubren_el_turno(corrida: Path):
    turnos = {t["IdTurno"]: t for t in leer(corrida, "turno")}
    grupos = agrupar_estados(corrida)
    assert len(grupos) == 27 * 28
    for (turno, _), estados in grupos.items():
        assert estados[0]["FechaHoraInicio"] == turnos[turno]["FechaHoraInicio"]
        assert estados[-1]["FechaHoraFin"] == turnos[turno]["FechaHoraFin"]
        for anterior, siguiente in zip(estados, estados[1:], strict=False):
            assert anterior["FechaHoraFin"] == siguiente["FechaHoraInicio"]
        assert sum(e["Minutos"] for e in estados) == MINUTOS_TURNO


def test_el_guion_da_c7_c8_y_c9(totales: dict):
    esperado = {
        "c07_voladura_min": Decimal(1080),
        "c07_detencion_corte_min": Decimal(48),
        "c07_cambio_frente_corte_min": Decimal(30),
        "c07_limpieza_min": Decimal(20),
        "c07_mantenimiento_min": Decimal(720),
        "c07_refrigerio_min": Decimal(690),
        "c08_disponibilidad_corte_pct": Decimal("95.83"),
        "c09_uso_corte_pct": Decimal("92.86"),
    }
    assert {codigo: totales[codigo] for codigo in esperado} == esperado


def test_la_lista_de_accion_tiene_las_cuatro_filas_firmadas(corrida: Path, totales: dict):
    codigos = {e["IdEquipo"]: e["CodigoEquipo"] for e in leer(corrida, "equipo")}
    equipos = [codigos[int(totales[f"c10_a{n}_id_equipo"])] for n in range(1, 5)]
    assert totales["c10_filas"] == 4
    assert equipos == ["C-14", "P-03", "C-07", "P-04"]
    assert totales["c10_a2_camiones_en_cola"] == 7
    assert totales["c10_a2_espera_mayor_min"] == Decimal("21.4")
    assert totales["c10_a3_desvio_pct"] == Decimal("30.0")


def test_las_cifras_de_la_simulacion_quedan_congeladas_y_en_rango(corrida: Path, totales: dict):
    assert totales["c11_toneladas_corte_t"] == 42_450
    assert totales["c12_cumplimiento_pct"] == Decimal("102.21")
    assert totales["c12_disponibilidad_pct"] == Decimal("89.31")
    assert totales["c12_uso_pct"] == Decimal("91.63")
    manifiesto = json.loads((corrida / "manifiesto.json").read_text(encoding="utf-8"))
    for codigo, rango in manifiesto["rangos"].items():
        assert Decimal(rango["minimo"]) <= totales[codigo] <= Decimal(rango["maximo"])


def test_en_el_corte_la_pala_p03_atiende_aunque_c14_este_detenido(corrida: Path):
    referencia = next(t for t in leer(corrida, "turno") if t["EsReferencia"])
    corte = referencia["FechaHoraInicio"] + CORTE
    grupos = agrupar_estados(corrida)

    def leer_al_corte(equipo: str) -> dict:
        return next(
            e
            for e in grupos[referencia["IdTurno"], equipo]
            if e["FechaHoraInicio"] < corte <= e["FechaHoraFin"]
        )

    assert leer_al_corte("P-03")["Causa"] != dim.ESPERA_CAMION
    assert leer_al_corte("C-14")["Causa"] == dim.SIN_CAUSA


@pytest.mark.parametrize(
    ("fase", "lugar", "campo"),
    [(dim.CARGA, "Frente P-01", "carga"), (dim.DESCARGA, CHANCADORA, "descarga")],
)
def test_un_camion_detenido_cede_el_puesto_y_termina_su_fase(fase: str, lugar: str, campo: str):
    turno = dim.listar_turnos(PARAMETROS)[0]
    libres = {e.codigo: [] for e in dim.listar_equipos(PARAMETROS)}

    def simular(ventanas: dict) -> ResultadoTurno:
        return SimulacionTurno(PARAMETROS, turno, ventanas, SEMILLA).simular()

    base = simular(libres)
    detenido = next(
        i
        for i in base.intervalos
        if i.equipo.startswith("C-") and i.causa == fase and i.lugar == lugar
    )
    desde, hasta = detenido.inicio + 1, detenido.inicio + 1 + a_decimas(60)
    parada = simular({**libres, detenido.equipo: [Ventana(desde, hasta, dim.FALLA)]})
    otros = [
        i
        for i in parada.intervalos
        if i.equipo.startswith("C-")
        and i.equipo != detenido.equipo
        and i.causa == fase
        and i.lugar == lugar
        and desde <= i.inicio < hasta
    ]
    assert otros

    def medir_fase(resultado: ResultadoTurno) -> int:
        ciclo = next(
            c
            for c in resultado.ciclos
            if c.camion == detenido.equipo and c.fin_carga > detenido.inicio
        )
        return getattr(ciclo, campo)

    assert medir_fase(parada) == medir_fase(base)


def test_el_manifiesto_versionado_esta_al_dia(corrida: Path):
    nuevo = (corrida / "manifiesto.json").read_bytes()
    assert nuevo == RUTA_MANIFIESTO.read_bytes().replace(b"\r\n", b"\n")
