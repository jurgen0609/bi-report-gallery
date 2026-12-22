"""Pruebas del barrido de textos por estado de los filtros.

Entradas  : textos inventados que cumplen y que fallan cada regla.
Salidas   : una prueba por regla, la del recorrido de los estados y la de la línea de comandos.
"""

import json
from pathlib import Path

import pytest

from herramientas.barrer_textos import barrer, extraer_visible, main, revisar_texto

RAIZ = Path(__file__).resolve().parents[2]
AJUSTES = {"ancho": {"Titular": 40}, "titulares": ["Titular", "Titular Detalle"], "omitir": []}


@pytest.mark.parametrize(
    "texto",
    [
        "El banco ganó 47.6 M más de lo planeado",
        "Acumulado de enero a setiembre vs el plan.",
        "Suma el real a julio y el plan de ago. a dic.",
        "Ventaja −0.4 M, +0.05 puntos y 10 meses.",
        "1 producto y 11 puntos",
        "P-03 va 1,435 t bajo su plan",
    ],
)
def test_un_texto_correcto_no_da_hallazgos(texto: str):
    assert revisar_texto("9", "LA Texto", texto, AJUSTES) == []


@pytest.mark.parametrize(
    ("texto", "regla"),
    [
        ("El banco va M bajo el plan.", "sin-valor"),
        ("Acumulado de enero a , vs el plan.", "sin-valor"),
        ("Saldos al cierre de .", "sin-valor"),
        ("La mora () del plan", "sin-valor"),
        ("Dos  espacios", "espacio-doble"),
        ("Cambia +0.0 puntos", "cero-con-signo"),
        ("La brecha es −0 M", "cero-con-signo"),
        ("Falta 1 puntos", "singular"),
        ("Sube la tasa; baja el riesgo", "punto-y-coma"),
    ],
)
def test_cada_regla_marca_su_caso(texto: str, regla: str):
    assert regla in {h.regla for h in revisar_texto("9", "LA Texto", texto, AJUSTES)}


def test_un_texto_vacio_o_con_error_se_reporta():
    assert [h.regla for h in revisar_texto("1", "LA Texto", "<div></div>", AJUSTES)] == ["vacio"]
    errores = revisar_texto("1", "LA Texto", "ERROR: no compila", AJUSTES)
    assert [h.regla for h in errores] == ["error-del-motor"]


def test_el_titular_respeta_su_ancho_y_su_mayuscula():
    reglas = {h.regla for h in revisar_texto("1", "Titular", "a" * 41, AJUSTES)}

    assert reglas == {"ancho", "frase-incompleta"}


def test_el_texto_visible_no_incluye_estilos_iconos_ni_etiquetas():
    valor = (
        "<style>a{color:red;}</style><div>Real <b>1,238</b> M</div><svg><path/></svg><p>Plan</p>"
    )

    assert extraer_visible(valor) == "Real 1,238 M\nPlan"


def test_barrer_recorre_listas_y_omite_lo_declarado():
    estados = [
        {"9|MYPE": {"Meses": [{"Cifra": "+0.0"}, {"Cifra": None}], "LA Marcador": "FotoMYPE;x"}}
    ]

    revisados, hallazgos = barrer(estados, {**AJUSTES, "omitir": ["Marcador"]})

    assert revisados == 1
    assert [(h.estado, h.medida, h.regla) for h in hallazgos] == [
        ("9|MYPE", "Cifra", "cero-con-signo")
    ]


def test_dos_titulares_no_empiezan_igual():
    estados = [
        {"1": {"Titular": "El banco ganó 1 M más"}},
        {"1": {"Titular Detalle": "El banco supera su mora"}},
    ]

    _, hallazgos = barrer(estados, AJUSTES)

    assert [h.regla for h in hallazgos] == ["titular-repetido"]


def test_la_linea_de_comandos_sale_con_1_si_hay_hallazgos(tmp_path: Path):
    bueno = tmp_path / "bueno.json"
    bueno.write_text(json.dumps({"1": {"LA Contexto": "Enero vs el plan."}}), encoding="utf-8")
    malo = tmp_path / "malo.json"
    malo.write_text(json.dumps({"1": {"LA Contexto": "Sube; baja"}}), encoding="utf-8")

    assert main(["--reporte", "finanzas-banca", str(bueno)]) == 0
    assert main(["--reporte", "finanzas-banca", str(malo)]) == 1


def test_los_ajustes_de_cada_reporte_nombran_medidas_del_modelo():
    for ajustes in RAIZ.glob("reportes/*/qa/textos.json"):
        modelo = next(ajustes.parents[1].glob("pbip/*.SemanticModel"))
        tmdl = (modelo / "definition/tables/Medidas.tmdl").read_text(encoding="utf-8")
        contenido = json.loads(ajustes.read_text(encoding="utf-8"))
        for medida in [*contenido["ancho"], *contenido["titulares"]]:
            assert f"measure '{medida}'" in tmdl, f"{ajustes}: {medida}"
