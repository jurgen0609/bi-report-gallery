"""Pruebas sin Desktop del cuadre del modelo contra el manifiesto.

Entradas  : ``herramientas.cuadre_modelo`` y un repo mínimo en una carpeta temporal.
Salidas   : una prueba por regla de lectura, de huella y de evaluación.
"""

import json
from decimal import Decimal
from pathlib import Path

import pytest

from herramientas.cuadre_modelo import (
    DECIMALES_DATOS,
    RAIZ,
    CifraEsperada,
    CuadreInvalidoError,
    armar_evidencia,
    calcular_huella,
    comparar,
    evaluar_cuadre,
    leer_esperadas,
    serializar_evidencia,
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


def armar_prototipo(raiz: Path, filas: list[dict], clave: str | list = "Indicador") -> Path:
    carpeta = armar_repo(raiz, ["monto"])
    datos = {"consultas": {"indicadores": filas}}
    (raiz / "datos.json").write_text(json.dumps(datos), encoding="utf-8")
    ruta = carpeta / "qa" / "cuadre.json"
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    configuracion["prototipo"] = {
        "datos": "datos.json",
        "claves": {"indicadores": clave},
        "omitir": ["Orden"],
    }
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")
    return carpeta


def test_el_prototipo_suma_una_cifra_por_celda(tmp_path: Path):
    filas = [{"Orden": 1, "Indicador": "roe", "Ejecutado": 18.648314, "Plan": None}]
    esperadas = leer_esperadas(tmp_path, armar_prototipo(tmp_path, filas))
    assert list(esperadas) == ["monto", "indicadores/roe/Ejecutado", "indicadores/roe/Plan"]
    assert esperadas["indicadores/roe/Ejecutado"].valor == Decimal("18.6483")
    assert esperadas["indicadores/roe/Plan"].valor is None


def test_una_celda_vacia_exige_que_el_modelo_tambien_la_deje_vacia():
    vacia = CifraEsperada("indicadores/cobertura/Plan", None, 4)
    assert comparar(vacia, None) is None
    assert "el prototipo la deja vacía" in comparar(vacia, 0.0)
    evidencia = armar_evidencia(
        {vacia.codigo: vacia},
        {"medido": "2026-12-07 10:00", "desktop": "2.160", "cifras": []},
        HUELLA,
    )
    assert evidencia["cifras"][0]["esperado"] is None


@pytest.mark.parametrize(
    ("filas", "clave"),
    [
        ([{"Indicador": "roe", "Plan": 1}, {"Indicador": "roe", "Plan": 2}], "Indicador"),
        ([{"Indicador": "roe", "Plan": 1}], "Concepto"),
        ([], "Indicador"),
    ],
)
def test_un_prototipo_con_clave_repetida_ausente_o_sin_filas_falla(tmp_path: Path, filas, clave):
    with pytest.raises(CuadreInvalidoError, match="Prototipo inválido"):
        leer_esperadas(tmp_path, armar_prototipo(tmp_path, filas, clave))


def test_las_esperadas_salen_del_manifiesto(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    assert leer_esperadas(tmp_path, carpeta) == {"monto": ESPERADAS["monto"]}


@pytest.mark.parametrize("cifras", [[], ["otra"]])
def test_una_lista_vacia_o_una_cifra_desconocida_falla(tmp_path: Path, cifras):
    with pytest.raises(CuadreInvalidoError, match="Cifra inválida"):
        leer_esperadas(tmp_path, armar_repo(tmp_path, cifras))


def sumar_turnos(raiz: Path, carpeta: Path, filas: list[dict]) -> Path:
    datos = {"consultas": {"cortes": filas}}
    (raiz / "turnos.json").write_text(json.dumps(datos), encoding="utf-8")
    ruta = carpeta / "qa" / "cuadre.json"
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    configuracion["turnos"] = {
        "datos": "turnos.json",
        "claves": {"cortes": ["IdTurno", "IdHora"]},
        "omitir": [],
    }
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")
    return carpeta


def test_una_clave_compuesta_arma_el_codigo_en_el_orden_de_la_lista(tmp_path: Path):
    filas = [
        {"IdHora": 7, "IdEquipo": 3, "Estado": "Demora"},
        {"IdHora": 7, "IdEquipo": 4, "Estado": "Productivo"},
    ]
    carpeta = armar_prototipo(tmp_path, filas, ["IdHora", "IdEquipo"])
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == ["monto", "indicadores/7|3/Estado", "indicadores/7|4/Estado"]
    assert esperadas["indicadores/7|3/Estado"].valor == "Demora"


@pytest.mark.parametrize(
    "filas",
    [
        [{"IdHora": 7, "IdEquipo": 3, "Plan": 1}, {"IdHora": 7, "IdEquipo": 3, "Plan": 2}],
        [{"IdHora": 7, "Plan": 1}],
        [{"IdHora": 7, "IdEquipo": None, "Plan": 1}, {"IdHora": 7, "IdEquipo": "*", "Plan": 2}],
    ],
)
def test_una_clave_compuesta_repetida_o_sin_su_columna_falla(tmp_path: Path, filas):
    carpeta = armar_prototipo(tmp_path, filas, ["IdHora", "IdEquipo"])
    with pytest.raises(CuadreInvalidoError, match="Prototipo inválido"):
        leer_esperadas(tmp_path, carpeta)


def test_un_texto_cuadra_solo_con_el_mismo_texto():
    texto = CifraEsperada("equipos/7|3/Estado", "Demora", 4)
    assert comparar(texto, "Demora") is None
    assert "el modelo da Reserva" in comparar(texto, "Reserva")
    assert "el modelo no la calcula" in comparar(texto, None)
    assert "se espera Demora" in comparar(texto, 1.0)


def test_un_numero_no_cuadra_con_un_texto():
    assert "se espera 1000" in comparar(ESPERADAS["ventas"], "1000")


def test_la_seccion_turnos_lleva_su_prefijo(tmp_path: Path):
    carpeta = armar_prototipo(tmp_path, [{"Indicador": "roe", "Plan": 1}])
    sumar_turnos(tmp_path, carpeta, [{"IdTurno": 26, "IdHora": 7, "RealCorteT": 42450}])
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == [
        "monto",
        "indicadores/roe/Plan",
        "turnos/cortes/26|7/RealCorteT",
    ]


def test_un_codigo_repetido_entre_secciones_falla(tmp_path: Path):
    carpeta = armar_prototipo(tmp_path, [{"Indicador": "roe", "Plan": 1}])
    repetido = "indicadores/roe/Plan"
    manifiesto = {"totales": {repetido: {"valor": "1", "decimales": 0}}}
    (tmp_path / "manifiesto.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    ruta = carpeta / "qa" / "cuadre.json"
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    configuracion["cifras"] = [repetido]
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")
    with pytest.raises(CuadreInvalidoError, match="Código repetido"):
        leer_esperadas(tmp_path, carpeta)


def test_una_clave_con_vacio_escribe_asterisco_y_sigue_unica(tmp_path: Path):
    filas = [
        {"Clave": "2026-S39", "Zona": None, "Monto": 1},
        {"Clave": "2026-S39", "Zona": "Norte", "Monto": 2},
        {"Clave": "2026-S40", "Zona": None, "Monto": 3},
    ]
    carpeta = armar_prototipo(tmp_path, filas, ["Clave", "Zona"])
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == [
        "monto",
        "indicadores/2026-S39|*/Monto",
        "indicadores/2026-S39|Norte/Monto",
        "indicadores/2026-S40|*/Monto",
    ]


def configurar(carpeta: Path, **cambios: object) -> None:
    ruta = carpeta / "qa" / "cuadre.json"
    configuracion = json.loads(ruta.read_text(encoding="utf-8"))
    configuracion.update(cambios)
    ruta.write_text(json.dumps(configuracion), encoding="utf-8")


def test_secciones_lee_las_cifras_de_otras_secciones_del_manifiesto(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["c01_meta", "c10_filas"])
    manifiesto = {
        "totales": {"monto": {"valor": "1", "decimales": 0}},
        "totales_comercial": {"c01_meta": {"valor": "409.4", "decimales": 1}},
        "totales_embudo": {"c10_filas": {"valor": "1191776", "decimales": 0}},
    }
    (tmp_path / "manifiesto.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    configurar(carpeta, secciones=["totales_comercial", "totales_embudo"])
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == ["c01_meta", "c10_filas"]
    assert esperadas["c01_meta"].valor == Decimal("409.4")


def test_sin_secciones_solo_se_leen_los_totales(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    manifiesto = {
        "totales": {"monto": {"valor": "258783.72", "decimales": 2}},
        "totales_comercial": {"monto": {"valor": "9", "decimales": 0}},
    }
    (tmp_path / "manifiesto.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    assert leer_esperadas(tmp_path, carpeta)["monto"].valor == Decimal("258783.72")


def test_un_codigo_en_dos_secciones_del_manifiesto_falla(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    cifra = {"monto": {"valor": "1", "decimales": 0}}
    manifiesto = {"totales": cifra, "totales_comercial": cifra}
    (tmp_path / "manifiesto.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    configurar(carpeta, secciones=["totales", "totales_comercial"])
    with pytest.raises(CuadreInvalidoError, match="Cifra inválida"):
        leer_esperadas(tmp_path, carpeta)


def armar_adicional(raiz: Path, carpeta: Path, manifiesto: dict, **adicional: object) -> None:
    (raiz / "modelo.json").write_text(json.dumps(manifiesto), encoding="utf-8")
    configurar(carpeta, adicionales=[{"manifiesto": "modelo.json", **adicional}])


def test_adicionales_suma_las_cifras_de_otro_manifiesto(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto", "k4"])
    cifra = {"k4": {"valor": "128.8157", "decimales": 4}}
    armar_adicional(tmp_path, carpeta, {"totales": cifra})
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == ["monto", "k4"]
    assert esperadas["k4"].valor == Decimal("128.8157")


def test_adicionales_lee_las_secciones_que_declara_cada_manifiesto(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto", "c13"])
    cifra = {"c13": {"valor": "3", "decimales": 0}}
    armar_adicional(tmp_path, carpeta, {"totales_modelo": cifra}, secciones=["totales_modelo"])
    assert leer_esperadas(tmp_path, carpeta)["c13"].valor == Decimal(3)


def test_un_codigo_repetido_entre_manifiestos_falla(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    armar_adicional(tmp_path, carpeta, {"totales": {"monto": {"valor": "1", "decimales": 0}}})
    with pytest.raises(CuadreInvalidoError, match="Cifra inválida.*monto"):
        leer_esperadas(tmp_path, carpeta)


def armar_manifiesto_con_dos_cifras(raiz: Path) -> None:
    totales = {"monto": {"valor": "1", "decimales": 0}, "otra": {"valor": "2", "decimales": 0}}
    (raiz / "manifiesto.json").write_text(json.dumps({"totales": totales}), encoding="utf-8")


def test_una_cifra_que_falta_en_cifras_y_en_fuera_del_modelo_falla(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    armar_manifiesto_con_dos_cifras(tmp_path)
    with pytest.raises(CuadreInvalidoError, match="Cobertura inválida: sin declarar: otra"):
        leer_esperadas(tmp_path, carpeta)


def test_una_cifra_en_cifras_y_en_fuera_del_modelo_falla(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto", "otra"])
    armar_manifiesto_con_dos_cifras(tmp_path)
    configurar(carpeta, fuera_del_modelo={"motivo": "no se carga", "cifras": ["otra"]})
    with pytest.raises(CuadreInvalidoError, match="en cifras y en fuera_del_modelo: otra"):
        leer_esperadas(tmp_path, carpeta)


@pytest.mark.parametrize(
    ("fuera_del_modelo", "causa"),
    [
        ({"motivo": "no se carga", "cifras": ["fantasma"]}, "fuera_del_modelo sin manifiesto"),
        ({"cifras": ["otra"]}, "fuera_del_modelo sin motivo"),
    ],
)
def test_fuera_del_modelo_exige_cifras_del_manifiesto_y_su_motivo(
    tmp_path: Path, fuera_del_modelo, causa
):
    carpeta = armar_repo(tmp_path, ["monto"])
    armar_manifiesto_con_dos_cifras(tmp_path)
    configurar(carpeta, fuera_del_modelo=fuera_del_modelo)
    with pytest.raises(CuadreInvalidoError, match=causa):
        leer_esperadas(tmp_path, carpeta)


def test_una_cifra_fuera_del_modelo_no_se_cuadra(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    armar_manifiesto_con_dos_cifras(tmp_path)
    configurar(carpeta, fuera_del_modelo={"motivo": "no se carga", "cifras": ["otra"]})
    assert list(leer_esperadas(tmp_path, carpeta)) == ["monto"]


def test_las_referencias_traen_valor_y_vacio(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    configurar(
        carpeta,
        referencias=[
            {"codigo": "ref/s39/decidida", "valor": 90, "decimales": 0},
            {"codigo": "ref/s40/dpy", "valor": None, "decimales": 1},
        ],
    )
    esperadas = leer_esperadas(tmp_path, carpeta)
    assert list(esperadas) == ["monto", "ref/s39/decidida", "ref/s40/dpy"]
    assert esperadas["ref/s39/decidida"] == CifraEsperada("ref/s39/decidida", Decimal(90), 0)
    assert esperadas["ref/s40/dpy"].valor is None


def test_una_referencia_de_texto_se_compara_exacta(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    configurar(
        carpeta,
        referencias=[{"codigo": "ref/titular", "valor": "133 a llamar", "decimales": 0}],
    )
    esperada = leer_esperadas(tmp_path, carpeta)["ref/titular"]
    assert comparar(esperada, "133 a llamar") is None
    assert comparar(esperada, "132 a llamar") is not None


def test_un_codigo_de_referencia_repetido_falla(tmp_path: Path):
    carpeta = armar_repo(tmp_path, ["monto"])
    configurar(carpeta, referencias=[{"codigo": "monto", "valor": 1, "decimales": 0}])
    with pytest.raises(CuadreInvalidoError, match="Código repetido"):
        leer_esperadas(tmp_path, carpeta)


def test_finanzas_conserva_los_codigos_de_su_evidencia():
    carpeta = RAIZ / "reportes" / "finanzas-banca"
    evidencia = json.loads((carpeta / "qa" / "cuadre-modelo.json").read_text(encoding="utf-8"))
    assert list(leer_esperadas(RAIZ, carpeta)) == [fila["codigo"] for fila in evidencia["cifras"]]


def test_la_evidencia_se_escribe_con_una_cifra_por_linea():
    evidencia = armar_evidencia(ESPERADAS, medicion(), HUELLA)
    texto = serializar_evidencia(evidencia)
    assert json.loads(texto) == evidencia
    lineas = [linea for linea in texto.splitlines() if '"codigo"' in linea]
    assert len(lineas) == len(ESPERADAS)
    assert all('"cuadra"' in linea for linea in lineas)
    assert texto.endswith("}\n")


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


@pytest.mark.parametrize(
    ("esperado", "obtenido"),
    [("37.8063", 37.80624999999999), ("-5.5485", -5.548449612403101)],
    ids=["mitad-exacta", "doble-redondeo"],
)
def test_una_celda_del_prototipo_se_redondea_como_al_extraerla(esperado, obtenido):
    celda = CifraEsperada("cortes/7/Valor", Decimal(esperado), 4, DECIMALES_DATOS)
    assert comparar(celda, obtenido) is None


def test_una_diferencia_real_en_el_cuarto_decimal_sigue_fallando():
    celda = CifraEsperada("cortes/7/Valor", Decimal("37.8063"), 4, DECIMALES_DATOS)
    assert comparar(celda, 37.8061) is not None


def test_una_cifra_del_manifiesto_no_pasa_por_la_normalizacion_de_datos():
    cifra = CifraEsperada("tasa", Decimal("12.3"), 1)
    assert comparar(cifra, 12.3499999) is None
    assert comparar(cifra._replace(decimales_origen=DECIMALES_DATOS), 12.3499999) is not None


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


def test_sin_huella_no_se_exige_el_modelo():
    evidencia = armar_evidencia(ESPERADAS, medicion(), "otra")
    assert evaluar_cuadre(ESPERADAS, evidencia).startswith("2 cifras cuadran")
