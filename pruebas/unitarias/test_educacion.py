"""Pruebas del origen, la lectura y las cifras del sector educación, sin red.

Entradas  : ``generadores.educacion`` y un CSV y un ZIP armados en la prueba.
Salidas   : un archivo que no es el esperado frena sin escribir, y una fila mal formada no pasa.
"""

import hashlib
import io
import zipfile

import httpx2
import pytest

from generadores.educacion import origen
from generadores.educacion.__main__ import COLUMNAS_ORIGEN, leer_alumnos
from generadores.educacion.cifras import etiquetar_regla


def armar_csv(columnas=COLUMNAS_ORIGEN, valores=None) -> bytes:
    """Arma un CSV como el de UCI: BOM, «;», CRLF y el encabezado con tabulador entre comillas."""
    fila = valores or ["Dropout" if columna == "Target" else "1" for columna in columnas]
    encabezado = ";".join(f'"{columna}"' if "\t" in columna else columna for columna in columnas)
    return f"{encabezado}\r\n{';'.join(fila)}\r\n".encode("utf-8-sig")


def armar_zip(contenido_csv: bytes) -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as archivo:
        archivo.writestr(origen.NOMBRE_CSV, contenido_csv)
    return memoria.getvalue()


def calcular_huella(contenido: bytes) -> origen.Huella:
    return origen.Huella(len(contenido), hashlib.sha256(contenido).hexdigest())


def test_un_archivo_distinto_del_esperado_frena_sin_escribir(tmp_path):
    carpeta = tmp_path / "origen"
    with pytest.raises(origen.OrigenInvalidoError, match="Huella inválida en uci_697.zip"):
        origen.obtener_csv(carpeta, lambda: armar_zip(armar_csv()))
    assert not carpeta.exists()


def test_un_csv_distinto_dentro_del_zip_esperado_frena(tmp_path, monkeypatch):
    contenido_zip = armar_zip(armar_csv())
    monkeypatch.setattr(origen, "HUELLA_ZIP", calcular_huella(contenido_zip))
    with pytest.raises(origen.OrigenInvalidoError, match="Huella inválida en data.csv"):
        origen.obtener_csv(tmp_path, lambda: contenido_zip)
    assert list(tmp_path.iterdir()) == []


def test_la_copia_verificada_evita_la_descarga(tmp_path, monkeypatch):
    contenido_csv = armar_csv()
    contenido_zip = armar_zip(contenido_csv)
    monkeypatch.setattr(origen, "HUELLA_ZIP", calcular_huella(contenido_zip))
    monkeypatch.setattr(origen, "HUELLA_CSV", calcular_huella(contenido_csv))
    assert origen.obtener_csv(tmp_path, lambda: contenido_zip) == contenido_csv

    def fallar() -> bytes:
        raise AssertionError("no debía descargar")

    assert origen.obtener_csv(tmp_path, fallar) == contenido_csv


def test_la_descarga_reintenta_y_luego_frena(monkeypatch):
    intentos = []

    def cortar(url, **opciones):
        intentos.append(url)
        raise httpx2.ConnectError("sin red")

    monkeypatch.setattr(origen.httpx2, "get", cortar)
    with pytest.raises(origen.OrigenInvalidoError, match="No se pudo descargar"):
        origen.descargar_zip()
    assert len(intentos) == origen.INTENTOS_DESCARGA


def test_lee_el_csv_con_bom_y_tabulador_y_numera_las_filas():
    tabla = leer_alumnos(armar_csv())
    assert tabla.column_names == ["Fila", *COLUMNAS_ORIGEN]
    assert tabla["Fila"].to_pylist() == [1]
    assert tabla["Marital status"].to_pylist() == [1]
    assert tabla["GDP"].to_pylist() == [1.0]


@pytest.mark.parametrize(
    "columnas", [COLUMNAS_ORIGEN[1:], (*COLUMNAS_ORIGEN, "Columna nueva")], ids=["falta", "sobra"]
)
def test_una_columna_de_mas_o_de_menos_frena(columnas):
    with pytest.raises(ValueError, match="Columnas inválidas"):
        leer_alumnos(armar_csv(columnas))


def test_una_celda_vacia_frena():
    valores = ["" if columna == "GDP" else "1" for columna in COLUMNAS_ORIGEN]
    with pytest.raises(ValueError, match="Celdas vacías"):
        leer_alumnos(armar_csv(valores=valores))


@pytest.mark.parametrize(
    ("inscritas", "aprobadas", "pension_al_dia", "codigos"),
    [
        (0, 0, 1, {"c08_marcados", "c08_bajo_mitad", "c08_sin_unidades"}),
        (6, 3, 1, set()),
        (7, 3, 1, {"c08_marcados", "c08_bajo_mitad"}),
        (6, 6, 0, {"c08_marcados", "c08_pension_atrasada"}),
    ],
)
def test_la_regla_simple_marca_menos_de_la_mitad_o_pension_atrasada(
    inscritas, aprobadas, pension_al_dia, codigos
):
    alumno = {
        "Curricular units 1st sem (enrolled)": inscritas,
        "Curricular units 1st sem (approved)": aprobadas,
        "Tuition fees up to date": pension_al_dia,
    }
    assert set(etiquetar_regla(alumno)) == codigos
