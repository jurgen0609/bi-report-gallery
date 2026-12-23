"""Pruebas de los literales del overlay «Origen y cifras de control» de cada reporte.

Entradas  : la medida del overlay de origen del PBIP, ``generadores/<sector>/manifiesto.json`` y
            la consulta de cifras de ``diseno/prototipo/datos.json``, de ``operaciones-mineria``
            (``finanzas-banca`` no lleva el overlay desde R8: D28).
            De ``comercial-banca`` y ``desercion-educacion``, que ya no lo llevan (D38 y D61):
            las medidas de su ayuda y ``diseno/fotos/fotos.json``.
Salidas   : una prueba por columna escrita en la medida y por reporte: Python, SQL y la semilla.
            Para los reportes sin overlay de origen: el autor de cada foto cuya licencia pide
            nombrarlo y, en ``desercion-educacion``, la cita de los datos en sus 2 ayudas.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Reporte:
    """Lo que cambia de un reporte a otro: carpetas, tablas de selección y cifras de control."""

    nombre: str
    sector: str
    # Tablas desconectadas que la columna DAX en vivo ignora, con un REMOVEFILTERS cada una y en
    # este orden.
    tablas_desconectadas: tuple[str, ...]
    # Consulta de ``datos.json`` con las cifras de control de dbt.
    consulta_cifras: str

    @property
    def carpeta(self) -> Path:
        return RAIZ / "reportes" / self.nombre

    @property
    def ruta_medidas(self) -> Path:
        carpeta_modelo = self.carpeta / "pbip" / f"{self.nombre}.SemanticModel"
        return carpeta_modelo / "definition" / "tables" / "Medidas.tmdl"

    @property
    def patron_fila(self) -> re.Pattern[str]:
        # Una fila de la tabla de la medida: orden, descripción, Python, SQL, DAX y decimales.
        quitar_filtros = r",\s*".join(
            rf"REMOVEFILTERS\(\s*{tabla}\s*\)" for tabla in self.tablas_desconectadas
        )
        return re.compile(
            r'\(\s*(?P<orden>\d+),\s*"(?P<descripcion>C\d+ [^"]+)",\s*(?P<python>-?[\d.]+),'
            rf"\s*(?P<sql>-?[\d.]+),\s*CALCULATE\(.*{quitar_filtros}\s*\),"
            r"\s*(?P<decimales>\d+)\s*\)"
        )


REPORTES = [
    Reporte("operaciones-mineria", "mineria", ("Corte",), consulta_cifras="control"),
]


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


@pytest.fixture(params=REPORTES, ids=lambda reporte: reporte.nombre, scope="module")
def reporte(request) -> Reporte:
    return request.param


@pytest.fixture(scope="module")
def manifiesto(reporte):
    return leer_json(RAIZ / "generadores" / reporte.sector / "manifiesto.json")


@pytest.fixture(scope="module")
def medidas(reporte):
    return reporte.ruta_medidas.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def filas(reporte, medidas, manifiesto):
    encontradas = [c.groupdict() for c in reporte.patron_fila.finditer(medidas)]
    codigos = sorted(manifiesto["totales"])
    assert [int(fila["orden"]) for fila in encontradas] == list(range(1, len(codigos) + 1))
    return dict(zip(codigos, encontradas, strict=True))


def test_cada_fila_nombra_la_cifra_de_su_codigo(filas):
    for codigo, fila in filas.items():
        assert fila["descripcion"].startswith(f"C{int(codigo[1:3])} "), codigo


def test_la_columna_python_es_la_del_manifiesto(reporte, filas, manifiesto):
    for codigo, fila in filas.items():
        total = manifiesto["totales"][codigo]
        assert Decimal(fila["python"]) == Decimal(total["valor"]), codigo
        assert int(fila["decimales"]) == total["decimales"], codigo


def test_la_columna_sql_es_la_de_dbt_en_el_prototipo(reporte, filas):
    datos = leer_json(reporte.carpeta / "diseno" / "prototipo" / "datos.json")
    cifras = {c["Codigo"]: c["Valor"] for c in datos["consultas"][reporte.consulta_cifras]}
    assert set(cifras) == set(filas)
    for codigo, fila in filas.items():
        assert Decimal(fila["sql"]) == Decimal(str(cifras[codigo])), codigo


def test_la_semilla_citada_es_la_del_manifiesto(medidas, manifiesto):
    assert re.findall(r"semilla (\d+)", medidas) == [str(manifiesto["semilla"])]


# Comercial no lleva overlay de origen: la licencia CC BY pide nombrar al autor en su ayuda.
COMERCIAL = RAIZ / "reportes" / "comercial-banca"
MEDIDAS_COMERCIAL = (
    COMERCIAL / "pbip" / "comercial-banca.SemanticModel" / "definition" / "tables" / "Medidas.tmdl"
)


def test_comercial_la_ayuda_nombra_a_cada_autor_que_lo_pide():
    texto = MEDIDAS_COMERCIAL.read_text(encoding="utf-8")
    inicio = texto.index("measure 'HTML Ayuda Metas'")
    ayuda = texto[inicio : texto.index("\n\tmeasure ", inicio + 1)]
    fotos = leer_json(COMERCIAL / "diseno" / "fotos" / "fotos.json")["fotos"]
    autores = [f["credito"].split(", de ")[-1] for f in fotos if f["licencia"] == "by 2.0"]

    assert autores
    for autor in autores:
        assert autor in ayuda, autor
    assert "(CC BY 2.0)" in ayuda


# Deserción tampoco: los autores de las fotos y la cita de UCI cierran su «¿Cómo leer?» (D61).
DESERCION = RAIZ / "reportes" / "desercion-educacion"
MEDIDAS_DESERCION = (
    DESERCION
    / "pbip"
    / "desercion-educacion.SemanticModel"
    / "definition"
    / "tables"
    / "Medidas.tmdl"
)
CITA_DATOS = "doi.org/10.24432/C5MC89 (CC BY 4.0)"


def leer_medida(ruta: Path, nombre: str) -> str:
    texto = ruta.read_text(encoding="utf-8")
    inicio = texto.index(f"measure '{nombre}'")
    return texto[inicio : texto.index("\n\tmeasure ", inicio + 1)]


@pytest.mark.parametrize("medida", ["HTML Ayuda Lista", "HTML Ayuda Modelo"])
def test_desercion_cada_ayuda_cita_el_origen_de_los_datos(medida):
    assert CITA_DATOS in leer_medida(MEDIDAS_DESERCION, medida)


def test_desercion_la_ayuda_de_las_fotos_nombra_a_cada_autor_que_lo_pide():
    ayuda = leer_medida(MEDIDAS_DESERCION, "HTML Ayuda Lista")
    fotos = leer_json(DESERCION / "diseno" / "fotos" / "fotos.json")["fotos"]
    autores = [
        f["credito"].split(", de ")[-1]
        for f in fotos
        if f["licencia"] in {"by 2.0", "by-sa 2.0"} and f["id"] != "todas"
    ]

    assert autores
    for autor in autores:
        assert autor in ayuda, autor
