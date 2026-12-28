"""Pruebas del origen de la mina: el sorteo de errores, lo que se escribe y su limpieza.

Entradas  : ``generadores.mineria`` con registros armados a mano y una carpeta temporal.
Salidas   : una prueba por regla de la spec, sección 11.
"""

import json
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

from generadores.comun.azar import crear_azar
from generadores.mineria import dimensiones as dim
from generadores.mineria import errores as err
from generadores.mineria import referencia as ref
from generadores.mineria.origen import armar_lecturas, escribir_lineas

INICIO = datetime(2026, 9, 30, 7)
TURNO = ref.Turno(27, "2026-09-30_A", INICIO, INICIO + timedelta(hours=12))
EQUIPOS = {
    **{f"P-{n:02d}": dim.PALA for n in range(1, 5)},
    **{f"C-{n:02d}": dim.CAMION for n in range(1, 25)},
}


def fechar(segundos: int) -> str:
    return (INICIO + timedelta(seconds=segundos)).isoformat()


def leer(segundos: int, zona: str, en_posicion: bool = False, carga: int = 0, mensaje: int = 1):
    return {
        "CodigoEquipo": "C-01",
        "Mensaje": mensaje,
        "FechaHora": fechar(segundos),
        "Zona": zona,
        "EnPosicion": en_posicion,
        "CargaUtilT": carga,
    }


def guardar(ruta: Path, registros: list) -> None:
    escribir_lineas(ruta, [r if isinstance(r, str) else json.dumps(r) for r in registros])


def test_cada_hora_de_equipo_tiene_un_error_como_maximo():
    plan = err.sortear_lecturas(EQUIPOS, 27, crear_azar(1, "origen.errores"))
    con_tardia = {clave[:2] for clave in plan.tardias}
    assert len(con_tardia) == err.HORAS_TARDIAS
    assert not set(plan.bloques) & set(plan.tardias)
    assert not {clave[:2] for clave in plan.bloques} & con_tardia
    assert Counter(b.tipo for b in plan.bloques.values()) == {
        tipo: cantidad for tipo, (cantidad, _) in err.BLOQUES.items()
    }


def test_el_turno_de_referencia_tiene_cada_error():
    plan = err.sortear_lecturas(EQUIPOS, 27, crear_azar(1, "origen.errores"))
    assert {b.tipo for (turno, _, _), b in plan.bloques.items() if turno == 27} == set(err.BLOQUES)
    assert {26, 27} <= {turno for turno, _, _ in plan.tardias}
    assert 27 in plan.turnos_desconocidos


def test_dos_escrituras_dan_los_mismos_bytes(tmp_path: Path):
    for nombre in ("uno", "dos"):
        escribir_lineas(tmp_path / nombre / "hora_01.json.gz", ["a", "b"])
    uno = (tmp_path / "uno" / "hora_01.json.gz").read_bytes()
    assert uno == (tmp_path / "dos" / "hora_01.json.gz").read_bytes()
    # Bytes 4 a 7 de la cabecera gzip: la fecha, en cero.
    assert uno[4:8] == bytes(4)


def test_la_tolva_sube_por_pase_y_sin_descarga_lleva_la_media():
    estados = [
        {"FechaHoraInicio": INICIO, "FechaHoraFin": INICIO + timedelta(seconds=40),
         "IdCausa": 1, "Lugar": "Frente P-01"},
        {"FechaHoraInicio": INICIO + timedelta(seconds=40),
         "FechaHoraFin": INICIO + timedelta(hours=12), "IdCausa": 2, "Lugar": "Rampa 1"},
    ]  # fmt: skip
    ciclo = {"FechaHoraFinCarga": estados[1]["FechaHoraInicio"], "FechaHoraFinDescarga": None}
    lecturas = armar_lecturas(
        estados, [{**ciclo, "Toneladas": 0}], {1: dim.CARGA, 2: dim.ACARREO}, False, 228
    )
    assert [lectura.carga_util for lectura in lecturas[:9]] == [
        0, 0, 57, 57, 114, 114, 171, 171, 228
    ]  # fmt: skip
    assert len(lecturas) == 8_640


@pytest.mark.parametrize(
    ("texto", "motivo"),
    [
        ('{"CodigoEquipo":"C-0', ref.ILEGIBLE),
        (json.dumps({**leer(-60, "Rampa 1", carga=999), "CodigoEquipo": "C-31"}), ref.DESCONOCIDO),
        (json.dumps(leer(86_400, "Rampa 1", carga=999)), ref.RELOJ),
        (json.dumps(leer(0, "Rampa 1", carga=-40)), ref.CARGA_IMPOSIBLE),
        (json.dumps(leer(0, "Rampa 1", carga=400)), None),
    ],
)
def test_una_linea_sale_por_la_primera_regla_que_incumple(texto: str, motivo: str | None):
    assert ref.clasificar(texto, TURNO, EQUIPOS)[0] == motivo


def test_las_lecturas_repetidas_tardias_y_en_desorden_se_cuentan(tmp_path: Path):
    guardar(tmp_path / "hora_01.json.gz", [leer(0, "Rampa 1"), leer(0, "Rampa 2", mensaje=2)])
    guardar(tmp_path / "reenvio.json.gz", [leer(3_605, "Rampa 1"), leer(3_600, "Rampa 1")])
    cuentas: Counter[str] = Counter()
    lecturas = ref.depurar_lecturas(tmp_path, TURNO, EQUIPOS, cuentas)["C-01"]
    assert [(x["FechaHora"], x["Zona"]) for x in lecturas] == [
        (fechar(0), "Rampa 2"),
        (fechar(3_600), "Rampa 1"),
        (fechar(3_605), "Rampa 1"),
    ]
    assert (cuentas["repetida"], cuentas["tardia"], cuentas["desorden"]) == (1, 2, 1)


def test_vale_el_mensaje_de_mayor_secuencia(tmp_path: Path):
    parada = {"IdParada": 7, "CodigoEquipo": "C-01"}
    guardar(tmp_path / "hora_01.json.gz", [{**parada, "Secuencia": 2, "IdCausa": 14}])
    guardar(
        tmp_path / "reenvio.json.gz",
        [{**parada, "Secuencia": 1, "IdCausa": 14}, {**parada, "Secuencia": 3, "IdCausa": 17}],
    )
    cuentas: Counter[str] = Counter()
    paradas = ref.depurar_paradas(tmp_path, cuentas)
    assert [p["IdCausa"] for p in paradas["C-01"]] == [17]
    assert (cuentas["paradas_corregidas"], cuentas["aperturas_atrasadas"]) == (1, 1)


@pytest.mark.parametrize(
    ("tipo", "zona", "en_posicion", "carga", "causa"),
    [
        (dim.PALA, "Frente P-01", True, None, dim.CARGA),
        (dim.PALA, "Frente P-01", False, None, dim.ESPERA_CAMION),
        (dim.CAMION, "Frente P-01", True, 57, dim.CARGA),
        (dim.CAMION, "Frente P-01", False, 0, dim.COLA_PALA),
        (dim.CAMION, "Rampa 1", False, 205, dim.ACARREO),
        (dim.CAMION, "Estacionamiento", False, 204, dim.RETORNO),
        (dim.CAMION, "Botadero Este", True, 228, dim.DESCARGA),
        (dim.CAMION, "Botadero Este", False, 228, dim.COLA_DESTINO),
    ],
)
def test_la_causa_sale_de_la_zona_la_posicion_y_la_tolva(tipo, zona, en_posicion, carga, causa):
    lectura = {"Zona": zona, "EnPosicion": en_posicion, "CargaUtilT": carga}
    assert ref.deducir_causa(tipo, lectura) == causa


def test_un_estado_empieza_en_multiplo_de_6_y_la_parada_manda():
    lecturas = [leer(s, "Rampa 1") for s in (0, 5, 10, 15, 20)]
    parada = {
        "IdParada": 1,
        "IdCausa": 17,
        "FechaHoraInicio": fechar(6),
        "FechaHoraFin": fechar(18),
    }
    intervalos = ref.armar_intervalos(lecturas, [parada], dim.CAMION, {17: dim.FALLA}, INICIO)
    assert [(i.causa, i.inicio, i.fin) for i in intervalos] == [
        (dim.RETORNO, 0, 6),
        (dim.FALLA, 6, 18),
        (dim.RETORNO, 18, 3_600),
    ]


def test_un_ciclo_va_de_la_llegada_a_la_pala_al_retorno():
    def tramo(causa: str, zona: str, inicio: int, fin: int, carga: int = 0) -> ref.Intervalo:
        return ref.Intervalo(causa, zona, inicio, fin, None, carga)

    intervalos = [
        tramo(dim.RETORNO, "Estacionamiento", 0, 600),
        tramo(dim.COLA_PALA, "Frente P-02", 600, 660),
        tramo(dim.CARGA, "Frente P-02", 660, 870),
        tramo(dim.ACARREO, "Rampa 1", 870, 1_950, 228),
        tramo(dim.DESCARGA, "Chancadora primaria", 1_950, 2_010, 228),
        tramo(dim.RETORNO, "Rampa 1", 2_010, 2_730),
        tramo(dim.COLA_PALA, "Frente P-02", 2_730, 3_600),
    ]
    [ciclo] = ref.armar_ciclos(intervalos, TURNO)
    assert ciclo["Pala"] == "P-02"
    assert ciclo["FechaHoraLlegadaPala"] == INICIO + timedelta(seconds=600)
    assert ciclo["FechaHoraLlegadaDestino"] == INICIO + timedelta(seconds=1_950)
    assert (ciclo["MinutosAcarreo"], ciclo["MinutosRetorno"]) == (Decimal(18), Decimal(12))
    assert ciclo["Toneladas"] == 228
