"""Pruebas de la validación del PBIP contra sus esquemas.

Entradas  : ``herramientas.esquemas_pbir`` y documentos armados en una carpeta temporal.
Salidas   : una prueba por regla de lectura, sustitución de esquema y tipado de tema.
"""

from pathlib import Path

import pytest

from herramientas.esquemas_pbir import (
    EsquemaNoPublicadoError,
    leer_tipos_visual,
    listar_documentos_pbir,
    tipar_temas,
    validar_contra_esquemas,
    versiones_anteriores,
)
from herramientas.resultado import CapaFallidaError

URL_PAGINA = "https://esquemas.prueba/page/schema.json"
URL_MEDIDA = "https://esquemas.prueba/medida/schema.json"
URL_REPORTE = "https://esquemas.test/report/{}/schema.json"
ESQUEMA_REPORTE = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "$schema": {"const": URL_REPORTE.format("3.2.0")},
        "layoutOptimization": {"type": "string"},
    },
    "additionalProperties": False,
}
URL_TEMA = "https://esquemas.prueba/reportThemeSchema-1.0.json"


# Reproduce la forma del esquema de Microsoft: slicer tipado y el resto por un comodín.
ESQUEMA_TEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "visualStyles": {
            "type": "object",
            "properties": {
                "slicer": {
                    "type": "object",
                    "properties": {
                        "*": {
                            "type": "object",
                            "properties": {
                                "border": {
                                    "type": "array",
                                    "items": {
                                        "type": "object",
                                        "properties": {"radius": {"type": "number"}},
                                    },
                                }
                            },
                        }
                    },
                }
            },
            "additionalProperties": {
                "type": "object",
                "additionalProperties": {
                    "type": "object",
                    "additionalProperties": {"type": "array"},
                },
            },
        }
    },
}


def armar_repo(raiz: Path, archivos: dict[str, str]) -> list[str]:
    for ruta, texto in archivos.items():
        destino = raiz / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
    return sorted(archivos)


def obtener_esquema_de_prueba(url: str) -> dict:
    esquemas = {
        URL_PAGINA: {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}, "width": {"$ref": URL_MEDIDA}},
        },
        URL_MEDIDA: {"$schema": "http://json-schema.org/draft-07/schema#", "type": "number"},
    }
    return esquemas[url]


def test_pbir_lee_solo_los_archivos_con_esquema_y_salta_la_cache(tmp_path: Path):
    armar_repo(
        tmp_path,
        {
            "r.Report/definition/pages/p1/page.json": (
                f'{{"$schema": "{URL_PAGINA}", "name": "p1"}}'
            ),
            "r.Report/StaticResources/tema.json": '{"name": "tema"}',
            "r.SemanticModel/.pbi/cache.json": f'{{"$schema": "{URL_PAGINA}"}}',
            "r.Report/fondo.svg": "<svg/>",
        },
    )
    assert list(listar_documentos_pbir(tmp_path)) == ["r.Report/definition/pages/p1/page.json"]


def test_pbir_con_json_roto_falla(tmp_path: Path):
    armar_repo(tmp_path, {"r.Report/definition/report.json": "{"})
    with pytest.raises(CapaFallidaError, match="JSON inválido"):
        listar_documentos_pbir(tmp_path)


def test_pbir_valido_contra_su_esquema_y_sus_referencias():
    documentos = {"page.json": {"$schema": URL_PAGINA, "name": "p1", "width": 1920}}
    assert validar_contra_esquemas(documentos, obtener_esquema_de_prueba) == ([], {}, [])


def test_pbir_que_rompe_su_esquema_da_archivo_y_ruta_del_dato():
    documentos = {"page.json": {"$schema": URL_PAGINA, "name": "p1", "width": "ancho"}}
    problemas = validar_contra_esquemas(documentos, obtener_esquema_de_prueba).problemas
    assert len(problemas) == 1
    assert problemas[0].startswith("page.json: /width: ")


def obtener_esquema_publicado_hasta(version: str):
    """Arma un obtener_esquema donde solo la versión dada de URL_REPORTE está publicada."""

    def obtener(url: str) -> dict:
        if url != URL_REPORTE.format(version):
            raise EsquemaNoPublicadoError(f"El esquema {url} no está publicado")
        return ESQUEMA_REPORTE

    return obtener


def test_versiones_anteriores_bajan_la_menor_hasta_cero():
    assert versiones_anteriores(URL_REPORTE.format("3.2.1")) == [
        URL_REPORTE.format("3.1.0"),
        URL_REPORTE.format("3.0.0"),
    ]
    assert versiones_anteriores("https://esquemas.test/sin-version.json") == []


def test_esquema_no_publicado_se_valida_contra_la_version_publicada_mas_alta():
    declarada = URL_REPORTE.format("3.4.0")
    documentos = {"report.json": {"$schema": declarada, "layoutOptimization": 1}}
    validacion = validar_contra_esquemas(documentos, obtener_esquema_publicado_hasta("3.2.0"))
    assert validacion.sustituciones == {declarada: URL_REPORTE.format("3.2.0")}
    assert validacion.problemas[0].startswith("report.json: /layoutOptimization: ")


def test_con_esquema_sustituido_solo_la_diferencia_de_version_va_a_aviso():
    declarada = URL_REPORTE.format("3.4.0")
    documentos = {"report.json": {"$schema": declarada, "layoutOptimization": "x", "nueva": 2}}
    validacion = validar_contra_esquemas(documentos, obtener_esquema_publicado_hasta("3.2.0"))
    assert validacion.problemas == []
    assert validacion.avisos == [
        f"report.json: /: nueva no existe en {URL_REPORTE.format('3.2.0')}"
    ]


def test_con_su_propio_esquema_una_propiedad_desconocida_frena():
    declarada = URL_REPORTE.format("3.2.0")
    documentos = {"report.json": {"$schema": declarada, "nueva": 2}}
    validacion = validar_contra_esquemas(documentos, obtener_esquema_publicado_hasta("3.2.0"))
    assert validacion.avisos == []
    assert validacion.problemas[0].startswith("report.json: /: Additional properties")


def test_esquema_sin_ninguna_version_publicada_frena():
    documentos = {"report.json": {"$schema": URL_REPORTE.format("3.4.0")}}
    with pytest.raises(EsquemaNoPublicadoError, match=r"3\.4\.0"):
        validar_contra_esquemas(documentos, obtener_esquema_publicado_hasta("4.0.0"))


def obtener_esquema_tema(url: str) -> dict:
    if url != URL_TEMA:
        raise EsquemaNoPublicadoError(f"El esquema {url} no está publicado")
    return ESQUEMA_TEMA


def armar_tema_prueba(radio) -> dict:
    return {"$schema": URL_TEMA, "visualStyles": {"*": {"*": {"border": [{"radius": radio}]}}}}


def test_un_radio_de_texto_pasa_el_comodin_y_frena_tipado():
    documentos = {"tema.json": armar_tema_prueba("doce")}
    assert validar_contra_esquemas(documentos, obtener_esquema_tema).problemas == []
    tipados = tipar_temas(documentos, ["slicer"])
    problemas = validar_contra_esquemas(tipados, obtener_esquema_tema).problemas
    assert len(problemas) == 1
    assert problemas[0].startswith(
        "tema.json (bloque * por tipo de visual): /visualStyles/slicer/*/border/0/radius: "
    )


def test_un_radio_numerico_pasa_tipado():
    tipados = tipar_temas({"tema.json": armar_tema_prueba(12)}, ["slicer", "image"])
    assert validar_contra_esquemas(tipados, obtener_esquema_tema).problemas == []


def test_tipar_respeta_el_tipo_que_el_tema_ya_declara_y_salta_lo_que_no_es_tema():
    tema = armar_tema_prueba(12)
    propio = {"*": {"border": [{"radius": 4}]}}
    tema["visualStyles"]["slicer"] = propio
    documentos = {
        "tema.json": tema,
        "page.json": {"$schema": URL_PAGINA, "visualStyles": tema["visualStyles"]},
        "sin-bloque.json": {"$schema": URL_TEMA, "visualStyles": {}},
    }
    copias = tipar_temas(documentos, ["image", "slicer"])
    assert list(copias) == ["tema.json (bloque * por tipo de visual)"]
    estilos = copias["tema.json (bloque * por tipo de visual)"]["visualStyles"]
    assert estilos["slicer"] == propio
    assert estilos["image"] == {"*": tema["visualStyles"]["*"]["*"]}
    assert "image" not in tema["visualStyles"]


def test_leer_tipos_visual_da_cada_tipo_una_vez_sin_grupos_ni_cache(tmp_path: Path):
    visuales = "r.Report/definition/pages/p1/visuals"
    armar_repo(
        tmp_path,
        {
            f"{visuales}/a/visual.json": '{"visual": {"visualType": "slicer"}}',
            f"{visuales}/b/visual.json": '{"visual": {"visualType": "image"}}',
            f"{visuales}/c/visual.json": '{"visual": {"visualType": "slicer"}}',
            f"{visuales}/g/visual.json": '{"visualGroup": {"displayName": "Grupo"}}',
            "r.Report/.pbi/definition/pages/p1/visuals/d/visual.json": (
                '{"visual": {"visualType": "cache"}}'
            ),
        },
    )
    assert leer_tipos_visual(tmp_path) == ["image", "slicer"]
