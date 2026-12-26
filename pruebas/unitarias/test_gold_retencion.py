"""Cuadra el gold de Retención, exportado de Fabric, con las cifras de control del generador.

Entradas  : los Parquet de reportes/retencion-salud/gold y el manifiesto del sector salud.
Salidas   : una prueba por garantía.
Ejecución : con pytest, sin Fabric ni Docker.
"""

import json
from decimal import Decimal
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from generadores.salud import reglas
from generadores.salud.__main__ import construir_tablas
from generadores.salud.cifras import calcular_cifras
from generadores.salud.parametros import cargar_parametros

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_GOLD = RAIZ / "reportes" / "retencion-salud" / "gold"
PARAMETROS = cargar_parametros()
CORTE = PARAMETROS["sector"]["corte"]
TOTALES = json.loads((RAIZ / "generadores/salud/manifiesto.json").read_text(encoding="utf-8"))[
    "totales"
]


def leer(tabla: str) -> list[dict]:
    return pq.read_table(CARPETA_GOLD / f"{tabla}.parquet").to_pylist()


def leer_total(codigo: str) -> Decimal:
    return Decimal(TOTALES[codigo]["valor"])


def reconstruir_limpias() -> dict[str, pa.Table]:
    """Arma persona, contrato y plaza con lo que guarda gold.

    Returns:
        Las tres tablas, con las columnas que leen las cifras de control.
    """
    movimientos = leer("hecho_movimiento")
    celdas = {f["CodigoPersona"]: f for f in leer("hecho_dotacion_mes") + movimientos}
    salidas = {m["CodigoPersona"]: m for m in movimientos if m["TipoMovimiento"] == "Salida"}
    personas = [
        {
            "CodigoPersona": p["CodigoPersona"],
            "IdServicio": celdas[p["CodigoPersona"]]["IdServicio"],
            "IdGrupo": celdas[p["CodigoPersona"]]["IdGrupo"],
            "FechaIngreso": p["FechaIngreso"],
            "FechaSalida": salidas.get(p["CodigoPersona"], {}).get("Fecha"),
            "IdMotivo": salidas.get(p["CodigoPersona"], {}).get("IdMotivo"),
        }
        for p in leer("dim_persona")
    ]
    return {
        "persona": pa.Table.from_pylist(personas),
        "contrato": pa.Table.from_pylist(leer("hecho_contrato")),
        "plaza": pa.Table.from_pylist(leer("hecho_plaza")),
    }


def test_las_cifras_calculadas_desde_gold_son_las_del_manifiesto():
    # Las cargas vienen del generador: los errores de C8 se cuadran en silver, no en gold.
    tablas = construir_tablas(PARAMETROS, PARAMETROS["sector"]["semilla"])
    cifras = calcular_cifras(PARAMETROS, {**tablas, **reconstruir_limpias()})
    assert cifras == {codigo: leer_total(codigo) for codigo in TOTALES}


def test_los_hechos_y_las_dimensiones_de_gold_llevan_las_mismas_cifras():
    dotacion = sum(f["FechaCierre"] == CORTE for f in leer("hecho_dotacion_mes"))
    costo = sum(
        m["CostoSeleccion"] + m["CostoSobretiempo"] + m["CostoInduccion"]
        for m in leer("hecho_movimiento")
        if m["TipoMovimiento"] == "Salida" and reglas.esta_en_ventana(m["Fecha"], CORTE)
    )
    por_grupo = {
        g["NombreGrupo"]: g["CostoSeleccion"] + g["CostoSobretiempo"] + g["CostoInduccion"]
        for g in leer("dim_grupo")
    }
    assert dotacion == leer_total("c11_dotacion_corte")
    assert costo == leer_total("c22_costo_estimado")
    assert por_grupo["Enfermeras"] == leer_total("c07_costo_salida_enfermera")
    assert por_grupo["Técnicos"] == leer_total("c07_costo_salida_tecnico")
