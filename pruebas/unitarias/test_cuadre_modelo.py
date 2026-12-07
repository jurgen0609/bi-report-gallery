"""Pruebas sin Desktop del cuadre del modelo contra el manifiesto.

Entradas  : ``herramientas.cuadre_modelo`` y un repo mínimo en una carpeta temporal.
Salidas   : una prueba por regla de lectura, de huella y de evaluación.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from herramientas.cuadre_modelo import (
    CifraEsperada,
    CuadreInvalidoError,
    armar_evidencia,
    calcular_huella,
    comparar,
    evaluar_cuadre,
    leer_esperadas,
)

HUELLA = "abc123"
ESPERADAS = {
    "ventas": CifraEsperada("ventas", Decimal(1000), 0),
    "monto": CifraEsperada("monto", Decimal("258783.72"), 2),
}


def medicion(ventas: float | None = 1000, monto: float | None = 258783.7200001) -> dict:
    cifras = [{"codigo": "ventas", "obtenido": ventas}, {"codigo": "monto", "obtenido": monto}]
    return {"medido": "2026-12-07 10:00", "desktop": "2.160", "cifras": cifras}


def armar_repo(raiz: Path, cifras: list[str]) -> Path:
    carpeta = raiz / "reportes" / "x"
    (carpeta / "qa").mkdir(parents=True)
    totales = {"totales": {"monto": {"valor": "258783.72", "decimales": 2}}}
    (raiz / "manifiesto.json").write_text(json.dumps(totales), encoding="utf-8")
    cuadre = {"manifiesto": "manifiesto.json", "cifras": cifras}
    (carpeta / "qa" / "cuadre.json").write_text(json.dumps(cuadre), encoding="utf-8")
    return carpeta


def test_las_esperadas_salen_del_manifiesto(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    assert leer_esperadas(tmp_path, carpeta) == {"monto": ESPERADAS["monto"]}


@pytest.mark.parametrize("cifras", [[], ["otra"]])
def test_una_lista_vacia_o_una_cifra_desconocida_falla(tmp_path: Path, cifras):
    with pytest.raises(CuadreInvalidoError, match="Cifra inválida"):
        leer_esperadas(tmp_path, armar_repo(tmp_path, cifras))


def test_sin_configuracion_falla(tmp_path: Path):
    with pytest.raises(CuadreInvalidoError, match="Falta"):
        leer_esperadas(tmp_path, tmp_path)


def test_huella_ignora_crlf_y_cambia_con_el_contenido(tmp_path: Path):
    tablas = tmp_path / "tables"
    tablas.mkdir()
    (tablas / "Medidas.tmdl").write_bytes(b"measure A = 1\n")
    huella_lf = calcular_huella(tmp_path)
    (tablas / "Medidas.tmdl").write_bytes(b"measure A = 1\r\n")
    assert calcular_huella(tmp_path) == huella_lf
    (tablas / "Medidas.tmdl").write_bytes(b"measure A = 2\n")
    assert calcular_huella(tmp_path) != huella_lf


def test_un_conteo_exige_igualdad_y_un_monto_redondea_a_sus_decimales():
    assert comparar(ESPERADAS["ventas"], 1000.0) is None
    assert comparar(ESPERADAS["ventas"], 999.6) is not None
    assert comparar(ESPERADAS["monto"], 258783.7200001) is None
    assert comparar(ESPERADAS["monto"], 258783.725) is not None
    assert "no la calcula" in comparar(ESPERADAS["monto"], None)


def test_todo_cuadra():
    evidencia = armar_evidencia(ESPERADAS, medicion(), HUELLA)
    assert all(fila["cuadra"] for fila in evidencia["cifras"])
    assert evaluar_cuadre(ESPERADAS, evidencia, HUELLA).startswith("2 cifras cuadran")


def test_una_cifra_fuera_o_ausente_falla_con_su_motivo():
    evidencia = armar_evidencia(ESPERADAS, medicion(ventas=999, monto=None), HUELLA)
    with pytest.raises(CuadreInvalidoError, match="no cuadran con el modelo: 2") as error:
        evaluar_cuadre(ESPERADAS, evidencia, HUELLA)
    assert "ventas: el modelo da 999" in error.value.salida


def test_huella_vieja_o_evidencia_ausente_falla():
    with pytest.raises(CuadreInvalidoError, match="El TMDL cambió"):
        evaluar_cuadre(ESPERADAS, armar_evidencia(ESPERADAS, medicion(), HUELLA), "otra")
    with pytest.raises(CuadreInvalidoError, match="Falta la evidencia"):
        evaluar_cuadre(ESPERADAS, None, HUELLA)
