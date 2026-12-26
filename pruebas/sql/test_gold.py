"""Pruebas de la carga de gold en un SQL Server local, contra las cifras del generador.

El contenedor usa la intercalación por defecto del Warehouse de Fabric, que distingue mayúsculas.
Lo propio de Fabric (nombres de tres partes entre lakehouse y warehouse) se imita con dos bases.

Entradas  : ``reportes/retencion-salud/sql``, los datos del generador y Docker.
Salidas   : una prueba por garantía.
Ejecución : con ``PRUEBA_SQL=1``; crea un contenedor temporal y lo quita al terminar.
"""

import os
import secrets
import subprocess
import time
from collections import Counter
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pytest

from generadores.salud.__main__ import construir_tablas
from generadores.salud.cifras import Datos, calcular_costo_salida, listar_contratos_vigentes
from generadores.salud.parametros import cargar_parametros

if os.environ.get("PRUEBA_SQL") != "1":
    pytest.skip("Sin PRUEBA_SQL=1: la prueba necesita Docker", allow_module_level=True)

IMAGEN = "mcr.microsoft.com/mssql/server:2022-CU27-GDR2-ubuntu-22.04"
INTERCALACION = "Latin1_General_100_BIN2_UTF8"
CARPETA_SQL = Path(__file__).resolve().parents[2] / "reportes" / "retencion-salud" / "sql"
FILAS_POR_INSERT = 1000
ESPERA_ARRANQUE_SEGUNDOS = 120
PARAMETROS = cargar_parametros()
CORTE = PARAMETROS["sector"]["corte"]
CARGAR = f"EXEC gold.CargarGold @FechaCorte = '{CORTE:%Y%m%d}';"

SILVER = {
    "persona": "CodigoPersona VARCHAR(8), IdServicio SMALLINT, IdGrupo SMALLINT, "
    "FechaIngreso DATE, FechaSalida DATE, IdMotivo SMALLINT",
    "contrato": "IdContrato INT, CodigoPersona VARCHAR(8), IdTipoContrato SMALLINT, "
    "FechaInicio DATE, FechaVencimiento DATE",
    "plaza": "IdPlaza INT, IdServicio SMALLINT, IdGrupo SMALLINT, "
    "FechaApertura DATE, FechaCobertura DATE",
    "servicio": "IdServicio SMALLINT, NombreServicio VARCHAR(40)",
    "grupo": "IdGrupo SMALLINT, NombreGrupo VARCHAR(20)",
    "motivo": "IdMotivo SMALLINT, NombreMotivo VARCHAR(40), Responsable VARCHAR(20), DaAccion BIT",
    "calendario": "IdFecha INT, Fecha DATE, Anio SMALLINT, NumeroMes SMALLINT, "
    "NombreMes VARCHAR(10), NumeroDiaSemana SMALLINT, NombreDia VARCHAR(10), PrimerDiaMes DATE",
    "antiguedad": "IdAntiguedad SMALLINT, NombreAntiguedad VARCHAR(20)",
    "hallazgo": "Tabla VARCHAR(10), Regla VARCHAR(3), Accion VARCHAR(12), FechaCarga DATE, "
    "Fila VARCHAR(8000)",
}


class Servidor:
    """SQL Server temporal en un contenedor, operado con ``sqlcmd``."""

    def __init__(self, nombre: str, clave: str) -> None:
        self.nombre = nombre
        self.entorno = {**os.environ, "SQLCMDPASSWORD": clave}

    def ejecutar(self, script: str, base: str = "wh_retencion") -> subprocess.CompletedProcess:
        comando = ["docker", "exec", "-i", "-e", "SQLCMDPASSWORD", self.nombre]
        comando += ["/opt/mssql-tools18/bin/sqlcmd", "-C", "-b", "-I", "-S", "localhost"]
        comando += ["-U", "sa", "-d", base, "-h", "-1", "-W", "-s", "|", "-f", "65001"]
        return subprocess.run(
            comando,
            input=f"SET NOCOUNT ON;\nGO\n{script}\nGO\n",
            capture_output=True,
            encoding="utf-8",
            env=self.entorno,
            check=False,
        )

    def correr(self, script: str, base: str = "wh_retencion") -> list[list[str]]:
        respuesta = self.ejecutar(script, base)
        assert respuesta.returncode == 0, respuesta.stdout + respuesta.stderr
        return [linea.split("|") for linea in respuesta.stdout.splitlines() if linea.strip()]


def escribir_literal(valor: object) -> str:
    if valor is None:
        return "NULL"
    if isinstance(valor, date):
        return f"'{valor:%Y%m%d}'"
    if isinstance(valor, str):
        return "'" + valor.replace("'", "''") + "'"
    return str(int(valor))


def armar_inserts(tabla: str, filas: list[dict]) -> str:
    valores = [f"({', '.join(map(escribir_literal, fila.values()))})" for fila in filas]
    columnas = ", ".join(filas[0])
    return "\n".join(
        f"INSERT INTO silver.{tabla} ({columnas}) VALUES "
        f"{f',{chr(10)}'.join(valores[i : i + FILAS_POR_INSERT])};"
        for i in range(0, len(valores), FILAS_POR_INSERT)
    )


@pytest.fixture(scope="module")
def tablas() -> dict:
    return construir_tablas(PARAMETROS, PARAMETROS["sector"]["semilla"])


@pytest.fixture(scope="module")
def datos(tablas: dict) -> Datos:
    return Datos(PARAMETROS, tablas)


@pytest.fixture(scope="module")
def servidor(tablas: dict) -> Iterator[Servidor]:
    nombre = f"gold-prueba-{secrets.token_hex(4)}"
    # La clave es de un solo uso y el contenedor no publica ningún puerto.
    clave = f"Aa1-{secrets.token_urlsafe(16)}"
    subprocess.run(
        ["docker", "run", "--rm", "-d", "--name", nombre, "-e", "ACCEPT_EULA=Y"]
        + ["-e", "MSSQL_SA_PASSWORD", IMAGEN],
        env={**os.environ, "MSSQL_SA_PASSWORD": clave},
        check=True,
        capture_output=True,
    )
    instancia = Servidor(nombre, clave)
    try:
        limite = time.monotonic() + ESPERA_ARRANQUE_SEGUNDOS
        while instancia.ejecutar("SELECT 1;", "master").returncode != 0:
            assert time.monotonic() < limite, "SQL Server no respondió a tiempo"
            time.sleep(3)
        for base in ("lh_retencion", "wh_retencion"):
            instancia.correr(f"CREATE DATABASE {base} COLLATE {INTERCALACION};", "master")
        creacion = [f"CREATE TABLE silver.{t} ({c});" for t, c in SILVER.items()]
        instancia.correr("EXEC ('CREATE SCHEMA silver;');\n" + "\n".join(creacion), "lh_retencion")
        for tabla in SILVER:
            if tabla != "hallazgo":
                filas = tablas[tabla].to_pylist()
                instancia.correr(armar_inserts(tabla, filas), "lh_retencion")
        # De bronze, la carga solo lee la fecha de cada cierre.
        instancia.correr(
            "EXEC ('CREATE SCHEMA bronze;');\nCREATE TABLE bronze.persona (FechaCarga DATE);\n"
            f"INSERT INTO bronze.persona VALUES ('20260831'), ('{CORTE:%Y%m%d}');",
            "lh_retencion",
        )
        for archivo in ("01_esquema_gold.sql", "02_cargar_gold.sql", "03_registro_corridas.sql"):
            instancia.correr((CARPETA_SQL / archivo).read_text(encoding="utf-8"))
        instancia.correr(CARGAR)
        yield instancia
    finally:
        subprocess.run(["docker", "rm", "-f", nombre], check=False, capture_output=True)


def contar(servidor: Servidor, consulta: str) -> int:
    return int(servidor.correr(consulta)[0][0])


def test_la_dotacion_por_cierre_servicio_y_grupo_es_la_del_generador(
    servidor: Servidor, datos: Datos
):
    filas = servidor.correr(
        "SELECT IdFecha, IdServicio, IdGrupo, COUNT(*) FROM gold.hecho_dotacion_mes "
        "GROUP BY IdFecha, IdServicio, IdGrupo;"
    )
    esperado = Counter(
        (int(f"{c:%Y%m%d}"), p["IdServicio"], p["IdGrupo"])
        for c in [datos.apertura, *datos.cierres]
        for p in datos.personas
        if p["FechaIngreso"] <= c and (p["FechaSalida"] is None or p["FechaSalida"] > c)
    )
    assert {(int(f), int(s), int(g)): int(n) for f, s, g, n in filas} == esperado


def test_las_salidas_del_anio_y_su_costo_son_los_del_generador(servidor: Servidor, datos: Datos):
    fila = servidor.correr(
        "SELECT COUNT(*), SUM(CostoSeleccion + CostoSobretiempo + CostoInduccion) "
        "FROM gold.hecho_movimiento WHERE TipoMovimiento = 'Salida' "
        f"AND Fecha > DATEADD(YEAR, -1, '{CORTE:%Y%m%d}');"
    )[0]
    salidas = datos.listar_salidas(CORTE)
    grupos = dict(enumerate(PARAMETROS["grupo"], start=1))
    costo = sum(calcular_costo_salida(PARAMETROS, grupos[p["IdGrupo"]]) for p in salidas)
    assert [int(v) for v in fila] == [len(salidas), costo]


def test_los_contratos_vigentes_del_corte_son_los_del_generador(servidor: Servidor, datos: Datos):
    filas = servidor.correr(
        "SELECT CodigoPersona, IdContrato FROM gold.hecho_contrato "
        f"WHERE FechaInicio <= '{CORTE:%Y%m%d}' "
        f"AND (FechaFinEfectivo IS NULL OR FechaFinEfectivo >= '{CORTE:%Y%m%d}') "
        "AND CodigoPersona IN (SELECT CodigoPersona FROM gold.hecho_dotacion_mes "
        f"WHERE FechaCierre = '{CORTE:%Y%m%d}');"
    )
    esperado = {
        (persona["CodigoPersona"], contrato["IdContrato"])
        for persona, contrato in listar_contratos_vigentes(datos, CORTE)
    }
    assert {(codigo, int(numero)) for codigo, numero in filas} == esperado


def test_dimensiones_completas_y_sin_avisos(servidor: Servidor):
    assert contar(servidor, "SELECT COUNT(*) FROM gold.dim_fecha;") == 6574
    assert contar(servidor, "SELECT COUNT(*) FROM gold.dim_motivo;") == 8
    assert contar(servidor, "SELECT COUNT(*) FROM gold.dim_grupo;") == 2
    assert contar(servidor, "SELECT COUNT(*) FROM gold.aviso_calidad;") == 0


def test_recargar_no_cambia_los_totales(servidor: Servidor):
    consulta = (
        "SELECT (SELECT COUNT(*) FROM gold.hecho_movimiento), "
        "(SELECT COUNT(*) FROM gold.hecho_dotacion_mes), "
        "(SELECT COUNT(*) FROM gold.hecho_plaza), (SELECT COUNT(*) FROM gold.hecho_contrato);"
    )
    antes = servidor.correr(consulta)
    servidor.correr(CARGAR)
    assert servidor.correr(consulta) == antes


def test_sin_corte_carga_hasta_el_ultimo_cierre_de_bronze(servidor: Servidor):
    servidor.correr("EXEC gold.CargarGold;")
    ultimo = servidor.correr(
        "SELECT CONVERT(CHAR(8), MAX(FechaCierre), 112) FROM gold.hecho_dotacion_mes;"
    )
    assert ultimo == [[f"{CORTE:%Y%m%d}"]]


def test_cada_corrida_queda_registrada_con_lo_publicado(servidor: Servidor, datos: Datos):
    for corrida, estado, detalle in (("uno", "correcta", ""), ("dos", "fallida", "R2")):
        servidor.correr(
            f"EXEC control.RegistrarCorrida '{corrida}', '{CORTE:%Y%m%d}', '20261001 05:00:00', "
            f"'{estado}', '{detalle}';"
        )
    filas = servidor.correr(
        "SELECT IdCorrida, Estado, CantidadMovimientos, Dotacion, CantidadHallazgos, "
        "COALESCE(Detalle, 'sin detalle') FROM control.corrida ORDER BY IdCorrida DESC;"
    )
    movimientos = str(contar(servidor, "SELECT COUNT(*) FROM gold.hecho_movimiento;"))
    dotacion = str(
        sum(
            p["FechaIngreso"] <= CORTE and (p["FechaSalida"] is None or p["FechaSalida"] > CORTE)
            for p in datos.personas
        )
    )
    assert filas == [
        ["uno", "correcta", movimientos, dotacion, "0", "sin detalle"],
        ["dos", "fallida", movimientos, dotacion, "0", "R2"],
    ]


def apartar_un_ingreso(servidor: Servidor) -> list[str]:
    fila = servidor.correr(
        "SELECT TOP (1) CodigoPersona, IdServicio, IdGrupo, "
        "CONVERT(CHAR(8), FechaIngreso, 112), CONVERT(CHAR(10), FechaIngreso, 23) "
        "FROM silver.persona WHERE FechaIngreso >= '20260101' AND FechaSalida IS NULL "
        "ORDER BY CodigoPersona;",
        "lh_retencion",
    )[0]
    servidor.correr(
        f"DELETE FROM silver.persona WHERE CodigoPersona = '{fila[0]}';", "lh_retencion"
    )
    return fila


def reponer(servidor: Servidor, fila: list[str]) -> None:
    codigo, servicio, grupo, ingreso, _ = fila
    servidor.correr(
        "DELETE FROM silver.hallazgo;\n"
        f"DELETE FROM silver.persona WHERE CodigoPersona = '{codigo}';\n"
        "INSERT INTO silver.persona VALUES "
        f"('{codigo}', {servicio}, {grupo}, '{ingreso}', NULL, NULL);",
        "lh_retencion",
    )


def test_r10_frena_un_ingreso_sin_explicar_y_deja_lo_publicado(servidor: Servidor):
    total = "SELECT COUNT(*) FROM gold.hecho_movimiento;"
    antes = contar(servidor, total)
    fila = apartar_un_ingreso(servidor)
    respuesta = servidor.ejecutar(CARGAR)
    assert respuesta.returncode != 0 and "R10" in respuesta.stdout
    assert contar(servidor, total) == antes
    reponer(servidor, fila)


def test_r10_admite_la_diferencia_que_explica_la_cuarentena(servidor: Servidor):
    fila = apartar_un_ingreso(servidor)
    codigo, servicio, _, _, ingreso = fila
    detalle = (
        f'{{"CodigoPersona":"{codigo}","IdServicio":{servicio},"IdGrupo":null,'
        f'"FechaIngreso":"{ingreso}"}}'
    )
    servidor.correr(
        "INSERT INTO silver.hallazgo VALUES "
        f"('persona', 'R2', 'cuarentena', '{CORTE:%Y%m%d}', '{detalle}');",
        "lh_retencion",
    )
    servidor.correr(CARGAR)
    reponer(servidor, fila)
    servidor.correr(CARGAR)


def test_r9_frena_una_salida_anterior_al_ingreso(servidor: Servidor):
    servidor.correr(
        "INSERT INTO silver.persona VALUES ('E99999', 1, 1, '20250610', '20250501', 1);",
        "lh_retencion",
    )
    respuesta = servidor.ejecutar(CARGAR)
    servidor.correr("DELETE FROM silver.persona WHERE CodigoPersona = 'E99999';", "lh_retencion")
    assert respuesta.returncode != 0 and "R9" in respuesta.stdout
