"""Pruebas de las reglas del modelo de abandono, con casos hechos a mano y sin datos reales.

Entradas  : ``ml.desercion`` y alumnos sintéticos.
Salidas   : la fuga, la partición y cada regla de la enmienda M1 frenan lo que no firma la spec.
"""

import json
import subprocess

import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pytest
from sklearn.linear_model import LogisticRegression

from ml.desercion import ParadaM1Error, registro, validacion, variables
from ml.desercion.catalogo import ATENDIBLES, VARIABLES, describir, es_atendible
from ml.desercion.datos import armar_alumnos, calcular_huella_ids, exigir_particion, partir
from ml.desercion.metricas import medir, medir_azar, ordenar, tomar_techo
from ml.desercion.modelos import crear_logistica, entrenar, predecir
from ml.desercion.razones import (
    armar_razon,
    calcular_pesos,
    elegir_razones,
    listar_razones_regla,
    sumar_aportes,
)
from ml.desercion.regla import calcular_nivel, puntuar
from ml.desercion.tablas import armar_calibracion, armar_grupo, armar_variable
from pruebas.alumnos_sinteticos import CARRERAS, crear_alumnos

SEMILLA = 20261213
# Sección 7 de la spec, escrita aparte del código para que una fuga no se copie sola.
FEATURES_FIRMADAS = [
    "modo_postulacion",
    "orden_postulacion",
    "codigo_carrera",
    "turno_diurno",
    "calificacion_previa",
    "nota_calificacion_previa",
    "escolaridad_madre",
    "escolaridad_padre",
    "ocupacion_madre",
    "ocupacion_padre",
    "nota_admision",
    "desplazado",
    "necesidades_especiales",
    "deudor",
    "pension_al_dia",
    "becario",
    "edad_ingreso",
    "unidades_acreditadas_s1",
    "unidades_inscritas_s1",
    "evaluaciones_s1",
    "unidades_aprobadas_s1",
    "nota_s1",
    "unidades_sin_evaluacion_s1",
    "tasa_desempleo",
    "tasa_inflacion",
    "variacion_pib",
]


@pytest.fixture(scope="module")
def alumnos():
    return armar_alumnos(crear_alumnos())


def armar_mano(**columnas):
    cantidad = len(next(iter(columnas.values())))
    columnas.setdefault("id_alumno", [f"A{numero:04d}" for numero in range(1, cantidad + 1)])
    return armar_alumnos(pa.table(columnas))


def test_las_features_son_las_26_firmadas():
    assert list(variables.LISTA_BLANCA) == FEATURES_FIRMADAS
    assert len(variables.LISTA_SENSIBILIDAD) == 23
    assert set(FEATURES_FIRMADAS) - set(variables.LISTA_SENSIBILIDAD) == {
        "deudor",
        "pension_al_dia",
        "becario",
    }


def test_el_modelo_entrenado_consume_solo_la_lista_blanca(alumnos):
    tuberia = entrenar(crear_logistica(), variables.LISTA_BLANCA, alumnos)
    nombres = [nombre for nombre, _, _ in tuberia["preparacion"].transformers]
    assert nombres == FEATURES_FIRMADAS
    assert tuberia.n_features_in_ == len(FEATURES_FIRMADAS)


@pytest.mark.parametrize("ajena", ["nota_s2", "situacion_final", "genero"])
def test_una_columna_fuera_de_la_lista_no_entra(alumnos, ajena):
    with pytest.raises(variables.FugaError, match=ajena):
        alumnos.armar_matriz([*variables.LISTA_BLANCA, ajena])


def test_la_particion_sintetica_cumple_c5_y_no_depende_del_orden_de_lectura(alumnos):
    entrenamiento, prueba = partir(alumnos, SEMILLA)
    exigir_particion(entrenamiento, prueba)
    assert (len(prueba), int(prueba.abandona.sum())) == (885, 284)
    assert prueba.ids.tolist() == sorted(prueba.ids.tolist())

    tabla = crear_alumnos()
    revuelta = tabla.take(np.random.default_rng(1).permutation(tabla.num_rows))
    _, otra = partir(armar_alumnos(revuelta), SEMILLA)
    assert calcular_huella_ids(otra) == calcular_huella_ids(prueba)


def test_una_particion_distinta_para_m1(alumnos):
    tabla = crear_alumnos(abandonos=1500)
    with pytest.raises(ParadaM1Error, match="C5"):
        exigir_particion(*partir(armar_alumnos(tabla), SEMILLA))


def test_k1_toma_los_empates_como_un_solo_umbral():
    abandona = np.array([1, 0, 1, 0])
    puntaje = np.array([0.9, 0.9, 0.5, 0.1])
    # Umbral 0.9: precisión 1/2 y recall 1/2; umbral 0.5: precisión 2/3 y recall 1.
    esperado = round(0.5 * 0.5 + 0.5 * 2 / 3, 4)
    ids = np.array(["A1", "A2", "A3", "A4"])
    assert medir(abandona, puntaje, ids)["K1"] == esperado
    assert medir(abandona, puntaje, ids[::-1])["K1"] == esperado


def test_los_cortes_desempatan_por_id():
    orden = ordenar(np.array([0.5, 0.9, 0.5]), np.array(["A3", "A2", "A1"]))
    assert orden.tolist() == [1, 2, 0]


def test_el_azar_es_la_esperanza_del_sorteo():
    abandona = np.array([1] * 5 + [0] * 15)
    # Capacidad de 20: 3. Brier de 0.25 constante: 5 x 0.5625 + 15 x 0.0625, sobre 20.
    assert medir_azar(abandona, 0.25) == {"K1": 0.25, "K2": 0.15, "K3": 0.25, "K5": 0.1875}


@pytest.mark.parametrize(
    ("porcentaje", "total", "esperado"),
    [(15, 885, 133), (15, 708, 107), (15, 707, 107), (7, 100, 7), (100, 885, 885)],
)
def test_hacia_arriba_en_enteros(porcentaje, total, esperado):
    assert tomar_techo(porcentaje, total) == esperado


def test_la_regla_marca_con_la_mitad_en_enteros_y_ordena_los_no_marcados():
    mano = armar_mano(
        unidades_inscritas_s1=[6, 6, 0, 6, 6],
        unidades_aprobadas_s1=[3, 2, 0, 5, 1],
        pension_al_dia=[1, 1, 1, 1, 0],
    )
    # Aprobar la mitad exacta no marca; sin inscritas marca; la pensión suma un nivel.
    assert calcular_nivel(mano).tolist() == [0, 1, 1, 0, 2]
    assert mano.ids[ordenar(puntuar(mano), mano.ids)].tolist() == [
        "A0005",
        "A0003",
        "A0002",
        "A0001",
        "A0004",
    ]
    assert [len(razones) for razones in listar_razones_regla(mano)] == [0, 1, 1, 0, 2]


def test_los_deciles_son_de_89_y_88(alumnos):
    _, prueba = partir(alumnos, SEMILLA)
    probabilidad = np.full(len(prueba), 0.5)
    tabla = armar_calibracion(prueba, probabilidad)
    assert tabla["Alumnos"].to_pylist() == [89] * 5 + [88] * 5


def test_un_grupo_sin_abandonos_lleva_recall_vacio():
    mano = armar_mano(
        situacion_final=["Dropout", "Graduate"],
        genero=[0, 1],
        nacionalidad=[1, 1],
        internacional=[0, 0],
        estado_civil=[1, 1],
        edad_ingreso=[18, 30],
        becario=[0, 0],
    )
    tabla = armar_grupo(mano, np.array([0.8, 0.2]), np.array([True, False]))
    hombres = next(f for f in tabla.to_pylist() if f["Grupo"] == "hombre")
    assert hombres["Recall"] is None
    assert hombres["GrupoChico"] is True
    mujeres = next(f for f in tabla.to_pylist() if f["Grupo"] == "mujer")
    assert float(mujeres["Recall"]) == 1.0


def test_las_razones_van_de_mayor_a_menor_y_en_empate_por_nombre():
    nombres = ["nota_s1", "becario", "edad_ingreso", "deudor", "desplazado"]
    aportes = [0.2, 0.5, 0.2, 0.0, -0.4]
    assert elegir_razones(aportes, nombres) == [
        ("becario", 0.5),
        ("edad_ingreso", 0.2),
        ("nota_s1", 0.2),
    ]
    assert elegir_razones([0.1, -0.1, 0.0, 0.0, 0.0], nombres) == [("nota_s1", 0.1)]


def armar_medias(pr_logistica, pr_boosting, recall_logistica=0.5, recall_regla=0.45):
    return {
        validacion.LOGISTICA: {"K1": pr_logistica, "K2": recall_logistica},
        validacion.BOOSTING: {"K1": pr_boosting},
        validacion.REGLA: {"K2": recall_regla},
    }


def test_la_logistica_gana_a_002_o_menos_y_si_no_para():
    # 0.6000 - 0.5800 en coma flotante da un poco más que 0.02.
    validacion.exigir_eleccion(armar_medias(0.58, 0.60))
    with pytest.raises(ParadaM1Error, match="D16"):
        validacion.exigir_eleccion(armar_medias(0.5799, 0.60))


@pytest.mark.parametrize(
    ("recall_modelo", "metodo"), [(0.50, "modelo"), (0.4999, "regla"), (0.60, "modelo")]
)
def test_el_umbral_de_entrada_es_de_5_puntos(recall_modelo, metodo):
    medias = armar_medias(0.6, 0.6, recall_logistica=recall_modelo, recall_regla=0.45)
    assert validacion.fijar_metodo_lista(medias) == metodo


def test_una_logistica_que_no_converge_para_m1(alumnos):
    with pytest.raises(ParadaM1Error, match="D32"):
        entrenar(LogisticRegression(max_iter=1), variables.LISTA_BLANCA, alumnos)


def test_las_probabilidades_salen_con_4_decimales_y_no_ven_el_segundo_semestre(alumnos):
    tuberia = entrenar(crear_logistica(), variables.LISTA_BLANCA, alumnos)
    probabilidad = predecir(tuberia, variables.LISTA_BLANCA, alumnos)
    assert np.array_equal(probabilidad, np.round(probabilidad, 4))

    tabla = crear_alumnos()
    futuro = tabla.set_column(
        tabla.column_names.index("nota_s2"), "nota_s2", pc.multiply(tabla["nota_s2"], 0.5)
    )
    otros = armar_alumnos(futuro)
    otra = entrenar(crear_logistica(), variables.LISTA_BLANCA, otros)
    assert np.array_equal(predecir(otra, variables.LISTA_BLANCA, otros), probabilidad)


def test_cada_variable_tiene_su_texto_con_el_valor(alumnos):
    valores = {nombre: columna[0].item() for nombre, columna in alumnos.columnas.items()}
    textos = [describir(v, valores, CARRERAS) for v in variables.LISTA_BLANCA]
    assert all(textos)
    ejemplo = {"unidades_aprobadas_s1": 2, "unidades_inscritas_s1": 6, "nota_admision": 102.0}
    assert describir("unidades_aprobadas_s1", ejemplo, CARRERAS) == (
        "aprobó 2 de 6 unidades del 1er semestre"
    )
    assert describir("nota_admision", ejemplo, CARRERAS) == "nota de admisión 102"


@pytest.mark.parametrize(
    ("variable", "valor", "texto"),
    [
        ("nota_admision", 99.94, "nota de admisión 99.9"),
        ("nota_admision", 99.96, "nota de admisión 100"),
        ("nota_admision", 102.5, "nota de admisión 103"),
        ("nota_calificacion_previa", 95.0, "nota de estudios previos 95.0"),
        ("variacion_pib", -4.06, "PIB del año de ingreso -4.1"),
        ("variacion_pib", 0.32, "PIB del año de ingreso 0.3"),
    ],
)
def test_la_cifra_de_la_razon_sigue_la_regla_del_reporte(variable, valor, texto):
    assert describir(variable, {variable: valor}, CARRERAS) == texto


def test_sin_unidades_inscritas_no_dice_0_de_0():
    ejemplo = {"unidades_aprobadas_s1": 0, "unidades_inscritas_s1": 0}
    assert describir("unidades_aprobadas_s1", ejemplo, CARRERAS) == (
        "no inscribió unidades en el 1er semestre"
    )


def test_la_dimension_de_variables_cubre_la_lista_blanca():
    assert list(VARIABLES) == list(variables.LISTA_BLANCA)
    tabla = armar_variable()
    assert tabla["Variable"].to_pylist() == FEATURES_FIRMADAS
    assert pc.sum(tabla["Atendible"]).as_py() == 11
    frases = dict(zip(tabla["Variable"].to_pylist(), tabla["Frase"].to_pylist(), strict=True))
    assert frases["pension_al_dia"] == "pensión no al día"
    assert frases["codigo_carrera"] == "carrera con más riesgo"


def test_el_peso_es_la_dispersion_del_aporte_y_no_crece_con_las_categorias(alumnos):
    tuberia = entrenar(crear_logistica(), variables.LISTA_BLANCA, alumnos)
    pesos = calcular_pesos(tuberia, variables.LISTA_BLANCA, alumnos)
    indices = tuberia["preparacion"].output_indices_
    coeficientes = np.abs(tuberia["estimador"].coef_[0])
    # Estandarizada, su aporte tiene la desviación de su coeficiente.
    assert pesos["nota_admision"] == round(float(coeficientes[indices["nota_admision"]][0]), 4)
    # Nominal: la suma de coeficientes de sus categorías la inflaría (D35).
    assert pesos["codigo_carrera"] < coeficientes[indices["codigo_carrera"]].sum()
    dispersion = sumar_aportes(tuberia, variables.LISTA_BLANCA, alumnos, alumnos).std(axis=0)
    posicion = variables.LISTA_BLANCA.index("codigo_carrera")
    assert pesos["codigo_carrera"] == round(float(dispersion[posicion]), 4)


def test_cada_razon_dice_si_el_tutor_la_puede_atender(alumnos):
    assert len(ATENDIBLES) == 11
    assert set(variables.LISTA_BLANCA) >= ATENDIBLES
    assert es_atendible("pension_al_dia")
    assert not es_atendible("codigo_carrera")
    with pytest.raises(KeyError):
        es_atendible("nota_s2")
    razones = armar_razon(alumnos, listar_razones_regla(alumnos), CARRERAS)
    # Las dos condiciones de la regla son atendibles.
    assert razones.num_rows > 0
    assert pc.all(razones["Atendible"]).as_py()


def test_el_registro_frena_otra_huella(tmp_path):
    ruta = tmp_path / "registro_prueba.json"
    registro.registrar(ruta, "abc123", "0" * 64)
    assert json.loads(ruta.read_text("utf-8"))["commit"] == "abc123"
    registro.exigir_huella(ruta, "0" * 64)
    with pytest.raises(ParadaM1Error, match="cambiaron"):
        registro.exigir_huella(ruta, "1" * 64)


def test_la_prueba_no_se_abre_con_codigo_sin_commit(tmp_path):
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    (tmp_path / "ml").mkdir()
    (tmp_path / "ml" / "modelo.py").write_text("", encoding="utf-8")
    with pytest.raises(ParadaM1Error, match="sin commit"):
        registro.leer_commit(tmp_path)
