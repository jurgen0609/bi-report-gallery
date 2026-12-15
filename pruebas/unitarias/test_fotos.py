"""Pruebas de la herramienta de fotos: recorte, tope de tamaño, tabla, créditos y licencias.

Entradas  : fotos sintéticas que cada prueba crea en una carpeta temporal.
Salidas   : ninguna; falla si una foto pasa el tope, si el texto base64 no vuelve a la imagen o si
            entra una licencia que no es abierta.
Ejecución : ``.venv/Scripts/python -m pytest pruebas/unitarias/test_fotos.py``.
"""

import base64
import csv
import io
import json
import random
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from herramientas import fotos

ANCHO = 640
ALTO = 192


def crear_degradado(ruta: Path, ancho: int = 600, alto: int = 420) -> None:
    """Guarda una foto con un degradado suave, que comprime bien."""
    imagen = Image.new("RGB", (ancho, alto))
    imagen.putdata(
        [(x * 255 // ancho, y * 255 // alto, 128) for y in range(alto) for x in range(ancho)]
    )
    imagen.save(ruta, "JPEG", quality=90)


def crear_ruido(ruta: Path, ancho: int = 900, alto: int = 600) -> None:
    """Guarda una foto de ruido, que comprime mal y obliga a reducirla."""
    datos = random.Random(7).randbytes(ancho * alto * 3)
    Image.frombytes("RGB", (ancho, alto), datos).save(ruta, "JPEG", quality=95)


def entrada(identificador: str = "empresas", **cambios: object) -> dict:
    """Arma una entrada válida del manifiesto."""
    base = {
        "id": identificador,
        "categoria": "Empresas",
        "archivo": f"{identificador}.jpg",
        "licencia": "by 2.0",
        "atribucion": '"Oficinas" by Autor is licensed under CC BY 2.0.',
        "origen": "https://example.org/foto",
    }
    return base | cambios


def test_el_recorte_da_el_tamano_de_la_tarjeta(tmp_path: Path):
    crear_degradado(tmp_path / "a.jpg")
    with Image.open(tmp_path / "a.jpg") as origen:
        recorte = fotos.recortar(origen, ANCHO, ALTO, (0.5, 0.5))
    assert recorte.size == (ANCHO, ALTO)


def test_el_punto_de_interes_mueve_el_recorte(tmp_path: Path):
    imagen = Image.new("RGB", (400, 400), (0, 0, 0))
    imagen.paste((255, 255, 255), (0, 300, 400, 400))
    arriba = fotos.recortar(imagen, 400, 100, (0.5, 0.0))
    abajo = fotos.recortar(imagen, 400, 100, (0.5, 1.0))
    assert arriba.getpixel((200, 50)) == (0, 0, 0)
    assert abajo.getpixel((200, 50)) == (255, 255, 255)


def test_una_foto_suave_cabe_con_calidad_alta(tmp_path: Path):
    crear_degradado(tmp_path / "a.jpg")
    with Image.open(tmp_path / "a.jpg") as origen:
        jpeg, calidad = fotos.comprimir(
            fotos.recortar(origen, ANCHO, ALTO, (0.5, 0.5)), fotos.MAXIMO_BYTES
        )
    assert len(jpeg) <= fotos.MAXIMO_BYTES
    assert calidad == fotos.CALIDAD_INICIAL


def test_una_foto_dificil_se_reduce_hasta_caber(tmp_path: Path):
    crear_ruido(tmp_path / "a.jpg")
    with Image.open(tmp_path / "a.jpg") as origen:
        jpeg, _ = fotos.comprimir(
            fotos.recortar(origen, ANCHO, ALTO, (0.5, 0.5)), fotos.MAXIMO_BYTES
        )
    assert len(jpeg) <= fotos.MAXIMO_BYTES
    assert Image.open(io.BytesIO(jpeg)).width < ANCHO


def test_una_foto_que_no_cabe_se_rechaza(tmp_path: Path):
    crear_ruido(tmp_path / "a.jpg")
    with Image.open(tmp_path / "a.jpg") as origen, pytest.raises(ValueError, match="no cabe"):
        fotos.comprimir(fotos.recortar(origen, ANCHO, ALTO, (0.5, 0.5)), 200)


def test_el_texto_base64_vuelve_a_la_misma_imagen():
    imagen = Image.new("RGB", (32, 10), (10, 120, 200))
    jpeg, _ = fotos.comprimir(imagen, fotos.MAXIMO_BYTES)
    texto = fotos.codificar(jpeg)
    assert texto.startswith(fotos.PREFIJO_DATA_URI)
    assert base64.b64decode(texto.removeprefix(fotos.PREFIJO_DATA_URI)) == jpeg


@pytest.mark.parametrize("licencia", ["by 2.0", "by-sa 4.0", "cc0 1.0", "pdm 1.0", "BY 3.0"])
def test_las_licencias_abiertas_entran(licencia: str):
    fotos.validar_entrada(entrada(licencia=licencia))


@pytest.mark.parametrize("licencia", ["by-nc 2.0", "by-nd 4.0", "all-rights-reserved"])
def test_una_licencia_que_no_es_abierta_se_rechaza(licencia: str):
    with pytest.raises(ValueError, match="Licencia no admitida"):
        fotos.validar_entrada(entrada(licencia=licencia))


@pytest.mark.parametrize("campo", ["atribucion", "origen", "licencia"])
def test_una_foto_sin_credito_se_rechaza(campo: str):
    with pytest.raises(ValueError, match=campo):
        fotos.validar_entrada(entrada(**{campo: ""}))


def test_el_mosaico_reune_4_fotos_en_el_tamano_de_la_tarjeta(tmp_path: Path):
    colores = [(200, 0, 0), (0, 200, 0), (0, 0, 200), (200, 200, 0)]
    rutas = [tmp_path / f"{indice}.png" for indice in range(4)]
    for ruta, color in zip(rutas, colores, strict=True):
        Image.new("RGB", (600, 420), color).save(ruta)
    mosaico = fotos.componer_mosaico(rutas, ANCHO, ALTO)
    esquinas = [(10, 10), (ANCHO - 10, 10), (10, ALTO - 10), (ANCHO - 10, ALTO - 10)]
    assert mosaico.size == (ANCHO, ALTO)
    assert [mosaico.getpixel(esquina) for esquina in esquinas] == colores


def test_un_mosaico_con_otra_cantidad_de_fotos_se_rechaza():
    mosaico = entrada(mosaico=["a.jpg", "b.jpg"])
    del mosaico["archivo"]
    with pytest.raises(ValueError, match="lleva 4 fotos"):
        fotos.validar_entrada(mosaico)


def test_preparar_escribe_la_tabla_y_los_creditos_con_el_tope(tmp_path: Path):
    crear_degradado(tmp_path / "empresas.jpg")
    crear_ruido(tmp_path / "mype.jpg")
    manifiesto = {"fotos": [entrada("empresas"), entrada("mype", categoria="MYPE")]}
    ruta = tmp_path / "fotos.json"
    ruta.write_text(json.dumps(manifiesto), encoding="utf-8")

    assert fotos.ejecutar_preparar(ruta) == 0

    with (tmp_path / "fotos.csv").open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    assert [fila["IdFoto"] for fila in filas] == ["empresas", "mype"]
    for fila in filas:
        assert int(fila["Bytes"]) <= fotos.MAXIMO_BYTES
        assert len(fila["Foto"]) < 32_000
        recorte = (tmp_path / "recortes" / f"{fila['IdFoto']}.jpg").read_bytes()
        assert fotos.codificar(recorte) == fila["Foto"]
    creditos = (tmp_path / "CREDITOS.md").read_text(encoding="utf-8")
    assert "- `mype`:" in creditos
    assert "https://example.org/foto" in creditos


def test_preparar_se_puede_reejecutar_con_los_mismos_bytes(tmp_path: Path):
    crear_degradado(tmp_path / "empresas.jpg")
    ruta = tmp_path / "fotos.json"
    ruta.write_text(json.dumps({"fotos": [entrada("empresas")]}), encoding="utf-8")
    fotos.ejecutar_preparar(ruta)
    primera = (tmp_path / "fotos.csv").read_bytes()
    fotos.ejecutar_preparar(ruta)
    assert (tmp_path / "fotos.csv").read_bytes() == primera


def test_preparar_devuelve_1_si_una_foto_no_cabe(tmp_path: Path):
    crear_ruido(tmp_path / "empresas.jpg")
    manifiesto = {"formato": {"maximoBytes": 300}, "fotos": [entrada("empresas")]}
    ruta = tmp_path / "fotos.json"
    ruta.write_text(json.dumps(manifiesto), encoding="utf-8")
    assert fotos.ejecutar_preparar(ruta) == 1
    assert not (tmp_path / "fotos.csv").exists()


def test_pedir_rechaza_una_direccion_que_no_es_https():
    with pytest.raises(ValueError, match="Dirección inválida"):
        fotos.pedir("http://example.org/foto.jpg")


def test_buscar_guarda_las_candidatas_con_la_forma_del_manifiesto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    resultado = {
        "title": "Oficinas",
        "license": "by",
        "license_version": "2.0",
        "attribution": "Atribución",
        "foreign_landing_url": "https://example.org/origen",
        "thumbnail": "https://example.org/miniatura.jpg",
    }

    def pedir_falso(url: str, destino: Path | None = None) -> bytes:
        if destino is None:
            return json.dumps({"results": [resultado, resultado]}).encode("utf-8")
        if "falla" in str(destino):
            raise subprocess.CalledProcessError(22, "curl")
        destino.write_bytes(b"jpg")
        return b""

    monkeypatch.setattr(fotos, "pedir", pedir_falso)
    candidatas = fotos.buscar_candidatas("empresas", "office", tmp_path)
    assert [foto["id"] for foto in candidatas] == ["empresas-1", "empresas-2"]
    assert candidatas[0]["licencia"] == "by 2.0"
    fotos.validar_entrada(candidatas[0])
    assert (tmp_path / "empresas-1.jpg").exists()


def test_buscar_rechaza_un_par_sin_termino():
    assert fotos.ejecutar_buscar(["solo-categoria"], Path("no-se-usa")) == 2
