"""Pruebas de la conformidad entre dos modelos semánticos con dos modelos mínimos.

Entradas  : ``herramientas.conformidad_modelos`` y modelos TMDL armados en una carpeta temporal.
Salidas   : una prueba por regla: tabla, columna, Parquet, medida y relación.
"""

import json
from pathlib import Path

import pytest

from herramientas import gate_qa
from herramientas.conformidad_modelos import (
    ConformidadInvalidaError,
    Medida,
    Modelo,
    Tabla,
    comparar_medidas,
    comprobar_conformidad,
    evaluar_reporte,
    leer_modelo,
)
from herramientas.resultado import CapaFallidaError

TABLAS = ["Plan", "Fecha"]


def columna(nombre: str, tipo: str = "int64", formato: str = "0", oculta: bool = True) -> str:
    lineas = [f"\tcolumn {nombre}", f"\t\tdataType: {tipo}"]
    lineas += ["\t\tisHidden"] if oculta else []
    lineas += [
        f"\t\tformatString: {formato}",
        "\t\tsummarizeBy: none",
        f"\t\tsourceColumn: {nombre}",
    ]
    return "\n".join(lineas) + "\n"


def tabla(nombre: str, columnas: list[str], parquet: str | None = None) -> str:
    texto = f"/// Propósito : tabla de prueba\ntable {nombre}\n\tlineageTag: x\n\n"
    texto += "\n".join(columnas) + "\n"
    if parquet:
        fuente = f'File.Contents(CarpetaGold & "\\{parquet}")'
        texto += f"\tpartition {nombre} = m\n\t\tmode: import\n\t\tsource =\n\t\t\t\tlet\n"
        texto += (
            f"\t\t\t\t    Fuente = Parquet.Document({fuente})\n\t\t\t\tin\n\t\t\t\t    Fuente\n"
        )
    return texto


def medidas(*definiciones: tuple[str, str, str]) -> str:
    texto = "table Medidas\n\tlineageTag: y\n\n"
    for nombre, expresion, formato in definiciones:
        lineas = expresion.split("\n")
        texto += f"\tmeasure '{nombre}' =\n" + "".join(f"\t\t\t{linea}\n" for linea in lineas)
        texto += f"\t\tformatString: {formato}\n\t\tdisplayFolder: Base\n\n"
    return texto


def escribir_modelo(raiz: Path, reporte: str, archivos: dict[str, str], relaciones: str) -> None:
    definicion = raiz / "reportes" / reporte / "pbip" / f"{reporte}.SemanticModel" / "definition"
    (definicion / "tables").mkdir(parents=True)
    for nombre, texto in archivos.items():
        (definicion / "tables" / f"{nombre}.tmdl").write_text(texto, encoding="utf-8")
    (definicion / "relationships.tmdl").write_text(relaciones, encoding="utf-8")


def relacion(origen: str, destino: str) -> str:
    return f"relationship {origen}-{destino}\n\tfromColumn: {origen}\n\ttoColumn: {destino}\n\n"


def archivos_base(**cambios: str) -> dict[str, str]:
    archivos = {
        "Plan": tabla(
            "Plan",
            [columna("IdFecha"), columna("Monto", "decimal", "#,0.0")],
            "hecho_plan.parquet",
        ),
        "Fecha": tabla(
            "Fecha", [columna("IdFecha"), columna("Anio", oculta=False)], "dim_fecha.parquet"
        ),
        "Medidas": medidas(
            ("Meta Desembolsos", "CALCULATE(\n    SUM( 'Plan'[Monto] )\n)", "#,0.0")
        ),
    }
    return archivos | cambios


RELACIONES = relacion("Plan.IdFecha", "Fecha.IdFecha")


def armar_repo(raiz: Path, derivado: dict[str, str], agrega: dict | None = None) -> Path:
    escribir_modelo(raiz, "base", archivos_base(), RELACIONES)
    escribir_modelo(raiz, "derivado", derivado, RELACIONES)
    carpeta = raiz / "reportes" / "derivado"
    (carpeta / "modelo").mkdir()
    declaracion = {"base": "base", "tablas": TABLAS, "agrega": agrega or {}}
    (carpeta / "modelo" / "conformidad.json").write_text(json.dumps(declaracion), encoding="utf-8")
    return carpeta


def diferencias_de(raiz: Path, derivado: dict[str, str], agrega: dict | None = None) -> list[str]:
    armar_repo(raiz, derivado, agrega)
    base = leer_modelo(raiz / "reportes" / "base" / "pbip" / "base.SemanticModel" / "definition")
    otro = leer_modelo(
        raiz / "reportes" / "derivado" / "pbip" / "derivado.SemanticModel" / "definition"
    )
    return comprobar_conformidad(base, otro, TABLAS, agrega or {})[0]


def test_modelos_iguales_pasan(tmp_path: Path):
    carpeta = armar_repo(tmp_path, archivos_base())
    assert evaluar_reporte(tmp_path, carpeta) == "2 tablas y 1 medidas"


def test_una_columna_agregada_y_declarada_pasa(tmp_path: Path):
    plan = tabla(
        "Plan",
        [columna("IdFecha"), columna("Monto", "decimal", "#,0.0"), columna("IdAgencia")],
        "hecho_plan.parquet",
    )
    assert diferencias_de(tmp_path, archivos_base(Plan=plan), {"Plan": ["IdAgencia"]}) == []


def test_una_columna_sin_declarar_falla(tmp_path: Path):
    plan = tabla(
        "Plan",
        [columna("IdFecha"), columna("Monto", "decimal", "#,0.0"), columna("IdAgencia")],
        "hecho_plan.parquet",
    )
    assert diferencias_de(tmp_path, archivos_base(Plan=plan)) == [
        "Plan[IdAgencia]: columna sin declarar"
    ]


def test_una_columna_que_falta_en_el_derivado_falla(tmp_path: Path):
    plan = tabla("Plan", [columna("IdFecha")], "hecho_plan.parquet")
    assert diferencias_de(tmp_path, archivos_base(Plan=plan)) == [
        "Plan[Monto]: falta en el modelo derivado"
    ]


def test_un_formato_distinto_falla(tmp_path: Path):
    plan = tabla(
        "Plan", [columna("IdFecha"), columna("Monto", "decimal", "#,0.00")], "hecho_plan.parquet"
    )
    resultado = diferencias_de(tmp_path, archivos_base(Plan=plan))
    assert resultado == ["Plan[Monto]: formatString distinto ('#,0.0' y '#,0.00')"]


def test_una_propiedad_de_visibilidad_distinta_falla(tmp_path: Path):
    fecha = tabla("Fecha", [columna("IdFecha"), columna("Anio", oculta=True)], "dim_fecha.parquet")
    resultado = diferencias_de(tmp_path, archivos_base(Fecha=fecha))
    assert resultado == ["Fecha[Anio]: isHidden distinto (None y 'true')"]


def test_un_parquet_distinto_falla(tmp_path: Path):
    plan = tabla(
        "Plan",
        [columna("IdFecha"), columna("Monto", "decimal", "#,0.0")],
        "hecho_plan_v2.parquet",
    )
    resultado = diferencias_de(tmp_path, archivos_base(Plan=plan))
    assert resultado == ["Plan: Parquet distinto (hecho_plan.parquet y hecho_plan_v2.parquet)"]


def test_una_medida_con_otra_expresion_falla(tmp_path: Path):
    otra = medidas(("Meta Desembolsos", "SUM( 'Plan'[Monto] ) * 2", "#,0.0"))
    resultado = diferencias_de(tmp_path, archivos_base(Medidas=otra))
    assert resultado == ["Medida 'Meta Desembolsos': expresión distinta"]


def test_una_medida_con_otro_formato_falla(tmp_path: Path):
    otra = medidas(("Meta Desembolsos", "CALCULATE(\n    SUM( 'Plan'[Monto] )\n)", "#,0"))
    resultado = diferencias_de(tmp_path, archivos_base(Medidas=otra))
    assert resultado == ["Medida 'Meta Desembolsos': formatString distinto ('#,0.0' y '#,0')"]


def test_los_espacios_de_una_expresion_no_cuentan(tmp_path: Path):
    otra = medidas(("Meta Desembolsos", "CALCULATE(   SUM( 'Plan'[Monto] ) )", "#,0.0"))
    assert diferencias_de(tmp_path, archivos_base(Medidas=otra)) == []


def test_una_medida_solo_del_derivado_no_se_compara(tmp_path: Path):
    otra = medidas(
        ("Meta Desembolsos", "CALCULATE(\n    SUM( 'Plan'[Monto] )\n)", "#,0.0"),
        ("Meta Prorrateada", "1", "0"),
    )
    assert diferencias_de(tmp_path, archivos_base(Medidas=otra)) == []


def test_una_medida_de_color_no_se_compara():
    def modelo(color: str) -> Modelo:
        tabla_medidas = Tabla((), {}, {"CO Accion": Medida(color, None)})
        return Modelo({"Medidas": tabla_medidas}, frozenset())

    assert comparar_medidas(modelo('"#07657D"'), modelo('"#2952B8"')) == ([], 0)


def test_una_relacion_que_falta_en_el_derivado_falla(tmp_path: Path):
    armar_repo(tmp_path, archivos_base())
    base = leer_modelo(
        tmp_path / "reportes" / "base" / "pbip" / "base.SemanticModel" / "definition"
    )
    sin_relacion = base._replace(relaciones=frozenset())
    resultado = comprobar_conformidad(base, sin_relacion, TABLAS, {})[0]
    assert resultado == ["Relación Plan.IdFecha a Fecha.IdFecha: falta en el modelo derivado"]


def test_una_tabla_que_falta_en_el_derivado_falla(tmp_path: Path):
    derivado = archivos_base()
    del derivado["Fecha"]
    assert diferencias_de(tmp_path, derivado)[0] == "Fecha: la tabla falta en el modelo derivado"


def test_evaluar_reporte_informa_las_diferencias(tmp_path: Path):
    plan = tabla("Plan", [columna("IdFecha")], "hecho_plan.parquet")
    carpeta = armar_repo(tmp_path, archivos_base(Plan=plan))
    with pytest.raises(ConformidadInvalidaError, match="1 diferencias con base") as error:
        evaluar_reporte(tmp_path, carpeta)
    assert "Plan[Monto]" in error.value.salida


def apuntar_gate_a(monkeypatch: pytest.MonkeyPatch, raiz: Path) -> None:
    monkeypatch.setattr(gate_qa, "RAIZ", raiz)
    monkeypatch.setattr(gate_qa, "CARPETA_REPORTES", raiz / "reportes")


def test_la_capa_reporte_suma_el_detalle_de_conformidad(tmp_path: Path, monkeypatch):
    armar_repo(tmp_path, archivos_base())
    apuntar_gate_a(monkeypatch, tmp_path)
    assert gate_qa.revisar_conformidad() == "conformidad: derivado 2 tablas y 1 medidas"


def test_la_capa_reporte_falla_con_las_diferencias(tmp_path: Path, monkeypatch):
    plan = tabla("Plan", [columna("IdFecha")], "hecho_plan.parquet")
    armar_repo(tmp_path, archivos_base(Plan=plan))
    apuntar_gate_a(monkeypatch, tmp_path)
    with pytest.raises(CapaFallidaError, match="derivado: 1 diferencias") as error:
        gate_qa.revisar_conformidad()
    assert "Plan[Monto]" in error.value.salida


def test_sin_declaracion_la_conformidad_no_se_revisa(tmp_path: Path, monkeypatch):
    (tmp_path / "reportes" / "x").mkdir(parents=True)
    apuntar_gate_a(monkeypatch, tmp_path)
    assert gate_qa.revisar_conformidad() is None
