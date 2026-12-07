"""Pruebas del gate: veredicto, reporte, documentación y Best Practice Analyzer.

Entradas  : ``herramientas.gate_qa`` y documentos armados en una carpeta temporal.
Salidas   : una prueba por regla.
"""

import json
from pathlib import Path

import pytest

from herramientas.gate_qa import (
    CAPAS,
    DOCUMENTOS_OBLIGATORIOS,
    ESTADO_FALLA,
    ESTADO_NO_APLICA,
    ESTADO_OK,
    MODO_CI,
    REGLA_MEDIDAS_SIN_USO,
    RUTA_INDICE_ADR,
    HallazgoBpa,
    NoAplica,
    ResultadoCapa,
    armar_reporte,
    capa_bpa,
    capa_propios,
    es_go,
    filtrar_hallazgos_bpa,
    leer_hallazgos_bpa,
    leer_medidas_reporte,
    listar_reportes,
    resumir_pytest,
    revisar_documentacion,
)
from herramientas.resultado import CapaFallidaError

ADR_COMPLETO = (
    "# ADR\n\n## Contexto\n\nx\n\n## Decisión\n\nx\n\n## Alternativas\n\nx\n\n## Consecuencias\n"
)
PUNTO_MEDIO = chr(0xB7)
RAYA_LARGA = chr(0x2014)
SALIDA_BPA = "\n".join(
    [
        "Tabular Editor 2.28.0",
        "Loading model...",
        "Running Best Practice Analyzer...",
        "=================================",
        'Measure [HTML Tarjeta] violates rule "[Maintenance] Remove unnecessary measures"',
        'Measure [PA Muerta] violates rule "[Maintenance] Remove unnecessary measures"',
        "Column 'Incidente'[Horas] violates rule \"[Performance] Do not use floating point\"",
        "=================================",
    ]
)


def armar_repo(raiz: Path, archivos: dict[str, str]) -> list[str]:
    for ruta, texto in archivos.items():
        destino = raiz / ruta
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
    return sorted(archivos)


def repo_completo() -> dict[str, str]:
    return {
        **{documento: "texto\n" for documento in DOCUMENTOS_OBLIGATORIOS},
        "docs/adr/0001-una-decision.md": ADR_COMPLETO,
        RUTA_INDICE_ADR: "- [0001](0001-una-decision.md)\n",
    }


def todas_ok() -> list[ResultadoCapa]:
    return [ResultadoCapa(capa, ESTADO_OK, "bien") for capa in CAPAS]


def test_es_go_con_todo_ok_o_no_aplica():
    assert es_go([*todas_ok(), ResultadoCapa("reporte", ESTADO_NO_APLICA, "sin PBIP")])


def test_una_falla_o_ningun_resultado_es_no_go():
    assert not es_go([*todas_ok(), ResultadoCapa("estilo", ESTADO_FALLA, "ruff: 1")])
    assert not es_go([])


def test_el_reporte_lleva_veredicto_salida_y_barra_escapada():
    falla = ResultadoCapa("seguridad", ESTADO_FALLA, "a | b", 1.0, "leak")
    reporte = armar_reporte([falla], MODO_CI, "commit abc1234, árbol limpio")
    assert reporte.startswith("# Gate QA: NO-GO")
    assert "| seguridad | FALLA | a \\| b | 1 |" in reporte
    assert "### seguridad" in reporte


def test_propios_no_aplica_en_el_ci():
    assert isinstance(capa_propios(MODO_CI), NoAplica)


def test_listar_reportes_solo_los_que_tienen_lo_pedido(tmp_path: Path):
    armar_repo(tmp_path, {"a/diseno/tokens.json": "{}", "b/spec.md": "x"})
    assert listar_reportes(tmp_path, "diseno/tokens.json") == [tmp_path / "a"]


def test_bpa_lee_cada_hallazgo():
    hallazgos = leer_hallazgos_bpa(SALIDA_BPA)
    assert len(hallazgos) == 3
    assert hallazgos[0] == HallazgoBpa("Measure [HTML Tarjeta]", REGLA_MEDIDAS_SIN_USO)
    assert hallazgos[2].objeto == "Column 'Incidente'[Horas]"


def test_bpa_sin_hallazgos_da_lista_vacia():
    assert leer_hallazgos_bpa("Loading model...\nRunning Best Practice Analyzer...\n") == []


@pytest.mark.parametrize(
    "salida",
    [
        "Loading model...\nError loading file: TmdlFormatException\n",
        "Running Best Practice Analyzer...\nError loading file\n",
        "",
    ],
)
def test_bpa_sin_cargar_el_modelo_falla(salida: str):
    with pytest.raises(CapaFallidaError, match="no cargó"):
        leer_hallazgos_bpa(salida)


def test_bpa_con_un_hallazgo_que_no_se_puede_leer_falla():
    salida = "Running Best Practice Analyzer...\nMeasure [X] violates the rule Y\n"
    with pytest.raises(CapaFallidaError, match="formato"):
        leer_hallazgos_bpa(salida)


def test_bpa_descarta_solo_las_medidas_sin_uso_que_usa_el_reporte():
    pendientes = filtrar_hallazgos_bpa(leer_hallazgos_bpa(SALIDA_BPA), {"HTML Tarjeta", "Horas"})
    assert [hallazgo.objeto for hallazgo in pendientes] == [
        "Measure [PA Muerta]",
        "Column 'Incidente'[Horas]",
    ]


def test_bpa_lee_las_medidas_del_reporte(tmp_path: Path):
    visual = {
        "visual": {
            "query": {"Values": [{"Measure": {"Expression": {}, "Property": "HTML Tarjeta"}}]},
            "objects": {"color": [{"Column": {"Expression": {}, "Property": "NombreModo"}}]},
        }
    }
    armar_repo(
        tmp_path,
        {
            "pbip/X.Report/definition/pages/p1/visuals/v1/visual.json": json.dumps(visual),
            "pbip/X.Report/.pbi/cache.json": json.dumps({"Measure": {"Property": "Cache"}}),
        },
    )
    assert leer_medidas_reporte(tmp_path) == {"HTML Tarjeta"}


def test_bpa_no_aplica_en_el_ci():
    assert isinstance(capa_bpa(MODO_CI), NoAplica)


def test_resumen_de_pytest():
    salida = "....\n========== 12 passed in 3.10s ==========\n"
    assert resumir_pytest(salida) == "12 passed in 3.10s"


def test_pytest_con_pruebas_saltadas_falla():
    with pytest.raises(CapaFallidaError, match="saltó"):
        resumir_pytest("..s\n10 passed, 1 skipped in 2.00s\n")


def test_documentacion_completa(tmp_path: Path):
    archivos = armar_repo(tmp_path, repo_completo())
    assert revisar_documentacion(tmp_path, archivos) == []


def test_documento_obligatorio_faltante(tmp_path: Path):
    contenido = repo_completo()
    del contenido["LICENSE"]
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == ["Falta LICENSE"]


def test_adr_sin_alternativas(tmp_path: Path):
    contenido = repo_completo()
    contenido["docs/adr/0002-otra.md"] = ADR_COMPLETO.replace("## Alternativas", "## Opciones")
    contenido[RUTA_INDICE_ADR] += "- [0002](0002-otra.md)\n"
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == [
        "docs/adr/0002-otra.md: faltan las secciones Alternativas"
    ]


def test_punto_medio_y_raya_larga(tmp_path: Path):
    contenido = repo_completo()
    contenido["README.md"] = f"uno\ndos {PUNTO_MEDIO} tres\ncuatro {RAYA_LARGA} cinco\n"
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == [
        "README.md:2: punto medio",
        "README.md:3: raya larga",
    ]


def test_indice_de_adr_faltante(tmp_path: Path):
    contenido = repo_completo()
    del contenido[RUTA_INDICE_ADR]
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == [f"Falta {RUTA_INDICE_ADR}"]


def test_indice_de_adr_sin_un_adr(tmp_path: Path):
    contenido = repo_completo()
    contenido["docs/adr/0002-otra.md"] = ADR_COMPLETO
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == [f"{RUTA_INDICE_ADR}: falta 0002-otra.md"]


def test_enlace_relativo_roto(tmp_path: Path):
    contenido = repo_completo()
    contenido["README.md"] = "uno\nVer [la guía](docs/falta.md#paso-1).\n"
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == ["README.md:2: enlace roto docs/falta.md"]


def test_enlace_que_sale_del_repo(tmp_path: Path):
    contenido = repo_completo()
    contenido["docs/nota.md"] = "Ver [la lista](../../lista.txt).\n"
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == [
        "docs/nota.md:1: enlace roto ../../lista.txt"
    ]


def test_enlaces_validos_y_los_que_no_se_revisan(tmp_path: Path):
    contenido = repo_completo()
    contenido["docs/img/captura de prueba.png"] = "png\n"
    contenido["README.md"] = (
        "[spec](docs/adr/0001-una-decision.md#contexto) y [ADR](docs/adr/) y [arriba](#resumen)\n"
        '![captura](docs/img/captura%20de%20prueba.png "título")\n'
        "[sitio](https://example.com/falta.md) y [correo](mailto:a@example.com)\n"
        "```text\n[en un bloque](no/existe.md)\n```\n"
    )
    contenido["docs/nota.md"] = "[readme](../README.md) y [raíz](/LICENSE)\n"
    archivos = armar_repo(tmp_path, contenido)
    assert revisar_documentacion(tmp_path, archivos) == []


def test_un_archivo_binario_no_se_revisa(tmp_path: Path):
    archivos = armar_repo(tmp_path, repo_completo())
    (tmp_path / "logo.png").write_bytes(b"\x89PNG\xff\xfe")
    assert revisar_documentacion(tmp_path, [*archivos, "logo.png"]) == []
