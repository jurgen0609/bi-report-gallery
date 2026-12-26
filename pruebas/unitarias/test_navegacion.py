"""Pruebas de la navegación propia de cada reporte de más de una página (ADR 0016).

Entradas  : ``pages.json``, ``page.json`` y ``visual.json`` del PBIP de cada reporte y el
            ``zonas.json`` de su chrome.
Salidas   : una prueba por reporte (una sola página visible y un botón de navegación sobre las
            pestañas) y las pruebas de que un botón ausente o corrido se reporta.

Un reporte sin ningún botón de navegación todavía no tiene sus páginas: se declara en
``ESPERAN_NAVEGACION`` y no se recorre. La prueba de guarda exige que esa lista sea exacta, así que
al poner los botones el reporte debe salir de ella y entrar al recorrido.
"""

import json
import shutil
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
TOLERANCIA_PX = 1


def leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def carpeta_paginas(carpeta: Path) -> Path:
    return next((carpeta / "pbip").glob("*.Report")) / "definition" / "pages"


def leer_orden(carpeta: Path) -> list[str]:
    return leer_json(carpeta_paginas(carpeta) / "pages.json")["pageOrder"]


def texto_literal(propiedades: dict, clave: str) -> str:
    """El texto de una propiedad literal de PBIR, sin sus comillas; vacío si no está."""
    literal = propiedades.get(clave, {}).get("expr", {}).get("Literal", {})
    return literal.get("Value", "").strip("'")


def destino_del_enlace(carpeta: Path, propiedades: dict) -> str | None:
    """La página a la que lleva un botón: por navegación o por la página de su bookmark."""
    tipo = texto_literal(propiedades, "type")
    if tipo == "PageNavigation":
        return texto_literal(propiedades, "navigationSection")
    if tipo == "Bookmark":
        nombre = texto_literal(propiedades, "bookmark")
        # Un marcador que elige una medida es un enlace de contenido (ADR 0029), no una pestaña.
        if not nombre:
            return None
        marcadores = carpeta_paginas(carpeta).parent / "bookmarks"
        ruta = marcadores / f"{nombre}.bookmark.json"
        return leer_json(ruta)["explorationState"]["activeSection"]
    return None


def leer_botones(carpeta: Path, pagina: str) -> list[dict]:
    """Los botones visibles de una página que llevan a otra, con su destino y su posición."""
    botones = []
    for ruta in (carpeta_paginas(carpeta) / pagina / "visuals").glob("*/visual.json"):
        contenido = leer_json(ruta)
        if contenido.get("isHidden"):
            continue
        objetos = contenido.get("visual", {}).get("visualContainerObjects", {})
        for enlace in objetos.get("visualLink", []):
            destino = destino_del_enlace(carpeta, enlace["properties"])
            # Un bookmark de la propia página abre o cierra un panel: no es navegación.
            if destino and destino != pagina:
                botones.append({"destino": destino, "posicion": contenido["position"]})
    return botones


def calza(posicion: dict, pestana: dict) -> bool:
    pares = (("x", "x"), ("y", "y"), ("width", "w"), ("height", "h"))
    return all(abs(posicion[eje] - pestana[lado]) <= TOLERANCIA_PX for eje, lado in pares)


def revisar_botones(carpeta: Path, indice: int, pestanas: list[dict]) -> list[str]:
    """Revisa los botones de una página contra las pestañas que dibuja su chrome.

    El botón de la pestaña propia es opcional: la página ya está abierta.

    Args:
        carpeta: ``reportes/<reporte>``.
        indice: posición de la página en ``pageOrder``.
        pestanas: ``zonas.json[].navegacion`` de la página, en el orden de las páginas.

    Returns:
        Un problema por botón que falta, sobra o no calza con su pestaña.
    """
    orden = leer_orden(carpeta)
    pagina = orden[indice]
    problemas = []
    cubiertas = []
    for boton in leer_botones(carpeta, pagina):
        destino = boton["destino"]
        if destino not in orden:
            problemas.append(f"{pagina}: un botón va a {destino}, que no existe")
        elif not calza(boton["posicion"], pestanas[orden.index(destino)]):
            problemas.append(f"{pagina}: el botón a {destino} no calza con su pestaña")
        else:
            cubiertas.append(destino)
    for destino in orden:
        veces = cubiertas.count(destino)
        if veces > 1:
            problemas.append(f"{pagina}: {veces} botones sobre la pestaña de {destino}")
        elif veces == 0 and destino != pagina:
            problemas.append(f"{pagina}: falta el botón a {destino}")
    return problemas


def revisar_navegacion(carpeta: Path) -> list[str]:
    """Revisa que un reporte de varias páginas se recorra solo con sus pestañas propias.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        Los problemas de visibilidad, pestañas y botones; vacío si cumple.
    """
    orden = leer_orden(carpeta)
    zonas = leer_json(carpeta / "diseno" / "chrome" / "salida" / "zonas.json")["paginas"]
    visibles = [
        pagina
        for pagina in orden
        if leer_json(carpeta_paginas(carpeta) / pagina / "page.json").get("visibility")
        != "HiddenInViewMode"
    ]
    problemas = []
    if len(visibles) != 1:
        problemas.append(f"hay {len(visibles)} páginas visibles y debe haber 1")
    if len(zonas) != len(orden):
        return [*problemas, f"el chrome tiene {len(zonas)} páginas y el informe {len(orden)}"]
    for indice, zona in enumerate(zonas):
        pestanas = zona.get("navegacion", [])
        if len(pestanas) != len(orden):
            problemas.append(f"{orden[indice]}: el chrome no dibuja una pestaña por página")
            continue
        problemas += revisar_botones(carpeta, indice, pestanas)
    return problemas


def tiene_navegacion(carpeta: Path) -> bool:
    """Dice si alguna página del reporte ya tiene un botón visible que navega a otra.

    Args:
        carpeta: ``reportes/<reporte>``.

    Returns:
        ``True`` si al menos una página de ``pageOrder`` tiene un botón de navegación.
    """
    return any(leer_botones(carpeta, pagina) for pagina in leer_orden(carpeta))


# Reportes de varias páginas cuyo modelo ya está y sus páginas no: el tramo de páginas los saca.
# Hoy, el modelo de retención: las páginas y sus botones son el bloque 6 del plan de V5.
ESPERAN_NAVEGACION = {"retencion-salud"}

VARIAS_PAGINAS = sorted(
    ruta.parents[4].name
    for ruta in (RAIZ / "reportes").glob("*/pbip/*.Report/definition/pages/pages.json")
    if len(leer_json(ruta)["pageOrder"]) > 1
)
REPORTES = [reporte for reporte in VARIAS_PAGINAS if tiene_navegacion(RAIZ / "reportes" / reporte)]


def test_hay_reportes_de_varias_paginas_que_revisar():
    assert {"finanzas-banca", "operaciones-mineria", "comercial-banca"} <= set(REPORTES)


def test_solo_esperan_navegacion_los_declarados():
    assert set(VARIAS_PAGINAS) - set(REPORTES) == ESPERAN_NAVEGACION


@pytest.mark.parametrize("reporte", REPORTES)
def test_cada_reporte_se_recorre_con_sus_pestanas(reporte: str):
    assert revisar_navegacion(RAIZ / "reportes" / reporte) == []


def test_los_marcadores_de_enlace_llevan_a_una_pagina_del_reporte():
    """Cada marcador de enlace de la página 1 existe y lleva a la página 2."""
    carpeta = RAIZ / "reportes" / "finanzas-banca"
    orden = leer_orden(carpeta)
    marcadores = sorted(
        (carpeta_paginas(carpeta).parent / "bookmarks").glob("Enlace*.bookmark.json")
    )
    assert len(marcadores) == 5
    for ruta in marcadores:
        contenido = leer_json(ruta)
        assert (
            contenido["name"]
            == contenido["displayName"]
            == ruta.name.removesuffix(".bookmark.json")
        )
        assert contenido["explorationState"]["activeSection"] == orden[1]


def test_los_marcadores_de_las_fotos_quedan_en_la_pagina_2():
    """Cada marcador de foto filtra el producto o lo quita, y no sale de la página 2."""
    carpeta = RAIZ / "reportes" / "finanzas-banca"
    orden = leer_orden(carpeta)
    marcadores = sorted(
        (carpeta_paginas(carpeta).parent / "bookmarks").glob("Foto*.bookmark.json")
    )
    assert [ruta.name.removesuffix(".bookmark.json") for ruta in marcadores] == [
        "FotoConsumo",
        "FotoEmpresas",
        "FotoHipotecario",
        "FotoMYPE",
        "FotoQuitar",
    ]
    for ruta in marcadores:
        contenido = leer_json(ruta)
        assert contenido["explorationState"]["activeSection"] == orden[1]
        assert contenido["options"]["targetVisualNames"] == ["p2_seg_producto"]


@pytest.fixture
def copia(tmp_path: Path) -> Path:
    origen = RAIZ / "reportes" / "finanzas-banca"
    destino = tmp_path / "finanzas-banca"
    shutil.copytree(origen / "pbip", destino / "pbip", ignore=shutil.ignore_patterns(".pbi"))
    shutil.copytree(origen / "diseno" / "chrome", destino / "diseno" / "chrome")
    return destino


def test_un_boton_ausente_se_reporta(copia: Path):
    shutil.rmtree(carpeta_paginas(copia) / "p1resultados" / "visuals" / "p1_btn_ir_estado")
    assert revisar_navegacion(copia) == ["p1resultados: falta el botón a p2estado"]


def test_un_boton_corrido_se_reporta(copia: Path):
    ruta = carpeta_paginas(copia) / "p2estado" / "visuals" / "p2_btn_ir_resultados" / "visual.json"
    contenido = leer_json(ruta)
    contenido["position"]["x"] += 2
    ruta.write_text(json.dumps(contenido), encoding="utf-8")
    assert revisar_navegacion(copia) == [
        "p2estado: el botón a p1resultados no calza con su pestaña",
        "p2estado: falta el botón a p1resultados",
    ]
