"""Pruebas de la guarda de cifras: qué entra en la huella y qué cambio la rompe.

Entradas  : ``herramientas.huella_medidas`` y un modelo TMDL mínimo escrito en la prueba.
Salidas   : una prueba por regla de la huella.
"""

import json
from pathlib import Path

import pytest

from herramientas.huella_medidas import (
    RUTA_HUELLA,
    HuellaInvalidaError,
    calcular_huella,
    evaluar_huella,
)

MEDIDAS = """table Medidas

\tmeasure 'Monto Ventas' = SUM( Venta[Monto] )
\t\tformatString: #,0

\tmeasure 'Ventas Netas' =
\t\t\tVAR _Base =
\t\t\t    [Monto Ventas]
\t\t\t
\t\t\tRETURN _Base - SUM( Venta[Neto] )
\t\tformatString: #,0

\tmeasure 'TX Titular Ventas' = "Ventas: " & [Ventas Netas]

\tmeasure 'CO Ventas' = "#2952B8"

\tmeasure 'Sin Consulta' = 1
"""

VENTA = """table Venta

\tcolumn Monto
\t\tdataType: decimal

\tcolumn Neto = Venta[Monto] - Venta[Descuento]
\t\tdataType: decimal

\tpartition Venta = m
\t\tsource = let x = 1 in x
"""

SELECTOR = """table Selector

\tpartition Selector = calculated
\t\tmode: import
\t\tsource =
\t\t\t\tDISTINCT( Venta[Monto] )
"""

CONSULTA = """// [Sin Consulta] queda fuera: está en un comentario.
EVALUATE
ROW( "[Sin Consulta]", [TX Titular Ventas], "Opciones", COUNTROWS( Selector ) )
"""


@pytest.fixture
def reporte(tmp_path: Path) -> Path:
    tablas = tmp_path / "pbip" / "r.SemanticModel" / "definition" / "tables"
    tablas.mkdir(parents=True)
    (tablas / "Medidas.tmdl").write_text(MEDIDAS, encoding="utf-8")
    (tablas / "Venta.tmdl").write_text(VENTA, encoding="utf-8")
    (tablas / "Selector.tmdl").write_text(SELECTOR, encoding="utf-8")
    (tmp_path / "qa").mkdir()
    (tmp_path / "qa" / "cuadre.dax").write_text(CONSULTA, encoding="utf-8")
    registrar(tmp_path)
    return tmp_path


def registrar(reporte: Path) -> None:
    (reporte / RUTA_HUELLA).write_text(json.dumps(calcular_huella(reporte)), encoding="utf-8")


def reemplazar(reporte: Path, tabla: str, viejo: str, nuevo: str) -> None:
    ruta = reporte / "pbip" / "r.SemanticModel" / "definition" / "tables" / f"{tabla}.tmdl"
    texto = ruta.read_text(encoding="utf-8")
    assert viejo in texto
    ruta.write_text(texto.replace(viejo, nuevo), encoding="utf-8")


def test_la_huella_sigue_las_dependencias_y_excluye_la_presentacion(reporte: Path):
    huella = calcular_huella(reporte)
    assert list(huella["objetos"]) == [
        "columna Venta[Neto]",
        "medida Monto Ventas",
        "medida Ventas Netas",
        "tabla Selector",
    ]
    assert huella["excluidas"] == ["TX Titular Ventas"]


@pytest.mark.parametrize(
    ("tabla", "viejo", "nuevo", "esperado"),
    [
        ("Medidas", "SUM( Venta[Monto] )", "SUM( Venta[Monto] ) * 2", "medida Monto Ventas"),
        ("Medidas", "RETURN _Base -", "RETURN _Base +", "medida Ventas Netas"),
        ("Venta", "- Venta[Descuento]", "+ Venta[Descuento]", "columna Venta[Neto]"),
        ("Selector", "DISTINCT(", "VALUES(", "tabla Selector"),
    ],
)
def test_un_cambio_de_cifra_rompe_la_huella(
    reporte: Path, tabla: str, viejo: str, nuevo: str, esperado: str
):
    reemplazar(reporte, tabla, viejo, nuevo)
    with pytest.raises(HuellaInvalidaError) as error:
        evaluar_huella(reporte)
    assert error.value.salida == f"cambió: {esperado}"


@pytest.mark.parametrize(
    ("viejo", "nuevo"),
    [
        ('"Ventas: "', '"Vendido: "'),
        ('"#2952B8"', '"#07657D"'),
        ("formatString: #,0", "formatString: #,0.0"),
        ("measure 'Sin Consulta' = 1", "measure 'Sin Consulta' = 2"),
    ],
)
def test_un_cambio_de_presentacion_no_rompe_la_huella(reporte: Path, viejo: str, nuevo: str):
    reemplazar(reporte, "Medidas", viejo, nuevo)
    assert evaluar_huella(reporte) == "4 objetos sin cambios"


def test_una_dependencia_nueva_tambien_se_reporta(reporte: Path):
    reemplazar(reporte, "Medidas", "SUM( Venta[Monto] )", "SUM( Venta[Monto] ) + [Sin Consulta]")
    with pytest.raises(HuellaInvalidaError) as error:
        evaluar_huella(reporte)
    assert "es nuevo: medida Sin Consulta" in error.value.salida


def test_sin_huella_registrada_falla(reporte: Path):
    (reporte / RUTA_HUELLA).unlink()
    with pytest.raises(HuellaInvalidaError, match="Falta"):
        evaluar_huella(reporte)


def test_sin_consultas_falla(reporte: Path):
    (reporte / "qa" / "cuadre.dax").unlink()
    with pytest.raises(HuellaInvalidaError, match="no tiene consultas"):
        calcular_huella(reporte)
