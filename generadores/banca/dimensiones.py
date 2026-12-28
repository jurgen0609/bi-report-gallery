"""Construye las dimensiones del banco y la red de agencias y ejecutivos con sus pesos.

Entradas  : la calibración y la semilla del sector.
Salidas   : las tablas calendario (una fila por día, de diciembre de 2024 a diciembre de 2026),
            agencia, producto, segmento, ejecutivo, rubro y escenario, y la red con la que se
            reparten los hechos.
"""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pyarrow as pa

from generadores.banca.calibracion import MESES, Calibracion
from generadores.comun.azar import crear_azar
from generadores.comun.calendario import construir_calendario

ULTIMO_DIA = date(2026, 12, 31)
SABADO = 6
ID_SEDE = 0
NOMBRE_SEDE = "Sede central"
SIN_PRODUCTO = "Sin producto"
SEGMENTOS = ("Banca Empresa", "Pequeña Empresa", "Personas Masivo", "Personas Preferente")
ESCENARIOS = (("AC", "Real"), ("PL", "Plan"), ("FC", "Forecast"))
ID_AC, ID_PL, ID_FC = 1, 2, 3

# Código, nombre, signo en el estado de resultados, tipo, es total, nivel del total y es saldo.
RUBROS = (
    ("ingresos_financieros", "Ingresos financieros", 1, "Resultado", False, 0, False),
    ("gastos_financieros", "Gastos financieros", -1, "Resultado", False, 0, False),
    ("margen_financiero_bruto", "Margen financiero bruto", 1, "Resultado", True, 1, False),
    ("provisiones", "Provisiones para créditos directos", -1, "Resultado", False, 0, False),
    ("margen_financiero_neto", "Margen financiero neto", 1, "Resultado", True, 2, False),
    ("ingresos_servicios", "Ingresos netos por servicios", 1, "Resultado", False, 0, False),
    ("gastos_personal", "Gastos de personal", -1, "Resultado", False, 0, False),
    ("gastos_generales", "Gastos generales", -1, "Resultado", False, 0, False),
    ("depreciacion", "Depreciación y amortización", -1, "Resultado", False, 0, False),
    ("resultado_operacion", "Resultado de operación", 1, "Resultado", True, 3, False),
    ("otros_ingresos_gastos", "Otros ingresos y gastos", 1, "Resultado", False, 0, False),
    ("impuesto_renta", "Impuesto a la renta", -1, "Resultado", False, 0, False),
    ("utilidad_neta", "Utilidad neta", 1, "Resultado", True, 4, False),
    ("meta_desembolsos", "Desembolsos", 1, "Meta", False, 0, False),
    ("meta_saldo_colocaciones", "Saldo de colocaciones", 1, "Meta", False, 0, True),
    ("meta_saldo_atrasada", "Saldo de cartera atrasada", 1, "Meta", False, 0, True),
)
ID_RUBRO = {rubro[0]: posicion for posicion, rubro in enumerate(RUBROS, start=1)}


@dataclass(frozen=True)
class Red:
    """Agencias y ejecutivos con el peso con que reciben saldo y operaciones.

    Attributes:
        peso_agencia: peso de cada agencia (filas 0 a 120; la 0, la sede, en cero).
        peso_producto: peso de cada agencia en cada producto (121 por 4).
        ejecutivos: por producto, los ejecutivos de cada agencia (121 por k); la sede en cero.
        peso_ejecutivo: por producto, el peso de cada uno de esos ejecutivos (121 por k).
    """

    peso_agencia: np.ndarray
    peso_producto: np.ndarray
    ejecutivos: list[np.ndarray]
    peso_ejecutivo: list[np.ndarray]


def listar_dias_habiles(calibracion: Calibracion) -> list[list[int]]:
    """Lista las claves de los días hábiles de cada mes del eje.

    Un día hábil no es sábado, domingo ni feriado nacional.

    Args:
        calibracion: la calibración, con los feriados.

    Returns:
        Una lista de ``AAAAMMDD`` por mes de ``MESES``.
    """
    feriados = set(calibracion.datos["feriados"]["fechas"])
    por_mes: list[list[int]] = [[] for _ in MESES]
    posicion = {(mes.year, mes.month): indice for indice, mes in enumerate(MESES)}
    calendario = construir_calendario(MESES[0], ULTIMO_DIA)
    for fecha, clave in zip(
        calendario["Fecha"].to_pylist(), calendario["IdFecha"].to_pylist(), strict=True
    ):
        if fecha.isoweekday() < SABADO and fecha not in feriados:
            por_mes[posicion[fecha.year, fecha.month]].append(clave)
    return por_mes


def construir_fechas(calibracion: Calibracion) -> pa.Table:
    """Arma la dimensión de fechas con la marca de día hábil.

    Args:
        calibracion: la calibración, con los feriados.

    Returns:
        El calendario común más ``EsDiaHabil``.
    """
    calendario = construir_calendario(MESES[0], ULTIMO_DIA)
    habiles = {clave for mes in listar_dias_habiles(calibracion) for clave in mes}
    es_habil = [clave in habiles for clave in calendario["IdFecha"].to_pylist()]
    return calendario.append_column("EsDiaHabil", pa.array(es_habil, pa.bool_()))


def construir_red(calibracion: Calibracion, semilla: int) -> Red:
    """Fija los pesos de agencias y ejecutivos.

    Args:
        calibracion: la calibración.
        semilla: semilla del sector.

    Returns:
        La red.
    """
    cartera = calibracion.datos["cartera"]
    cantidades = cartera["agencias_por_zona"]
    total = sum(cantidades)
    dispersion = cartera["dispersion_agencia"]
    tamanos = crear_azar(semilla, "agencia.peso").lognormal(0.0, dispersion, total)
    peso = np.zeros(total + 1)
    inicio = 1
    for cantidad, peso_zona in zip(cantidades, cartera["peso_zona"], strict=True):
        parte = tamanos[inicio - 1 : inicio - 1 + cantidad]
        peso[inicio : inicio + cantidad] = peso_zona * parte / parte.sum()
        inicio += cantidad
    ruido = crear_azar(semilla, "agencia.producto").lognormal(
        0.0, dispersion / 2, (total + 1, len(calibracion.productos))
    )
    grupos = ("empresa", "pyme", "personas")
    tamano_grupo = [cartera[f"ejecutivos_{grupo}"] for grupo in grupos]
    por_agencia = sum(tamano_grupo)
    claves = np.zeros((total + 1, por_agencia), dtype=np.int64)
    claves[1:] = np.arange(1, total * por_agencia + 1).reshape(total, por_agencia)
    pesos_ejecutivo = crear_azar(semilla, "ejecutivo.peso").lognormal(
        0.0, 0.3, (total + 1, por_agencia)
    )
    ejecutivos, pesos = [], []
    for producto in calibracion.productos:
        grupo = grupos.index(producto["cartera_ejecutivo"])
        desde = sum(tamano_grupo[:grupo])
        columnas = slice(desde, desde + tamano_grupo[grupo])
        ejecutivos.append(claves[:, columnas])
        pesos.append(pesos_ejecutivo[:, columnas])
    return Red(peso, peso[:, None] * ruido, ejecutivos, pesos)


def construir_agencias(calibracion: Calibracion) -> pa.Table:
    """Arma la dimensión de agencias, con la sede central.

    Args:
        calibracion: la calibración.

    Returns:
        Una fila por agencia y una para la sede.
    """
    cartera = calibracion.datos["cartera"]
    filas = [
        {
            "IdAgencia": ID_SEDE,
            "CodigoAgencia": "SEDE",
            "NombreAgencia": NOMBRE_SEDE,
            "Zona": NOMBRE_SEDE,
            "OrdenZona": 0,
            "EsSede": True,
        }
    ]
    zonas = zip(cartera["zonas"], cartera["siglas"], cartera["agencias_por_zona"], strict=True)
    for orden, (zona, sigla, cantidad) in enumerate(zonas, start=1):
        for numero in range(1, cantidad + 1):
            codigo = f"{sigla}-{numero:02d}"
            filas.append(
                {
                    "IdAgencia": len(filas),
                    "CodigoAgencia": codigo,
                    "NombreAgencia": f"Agencia {codigo}",
                    "Zona": zona,
                    "OrdenZona": orden,
                    "EsSede": False,
                }
            )
    esquema = pa.schema(
        [
            ("IdAgencia", pa.int16()),
            ("CodigoAgencia", pa.string()),
            ("NombreAgencia", pa.string()),
            ("Zona", pa.string()),
            ("OrdenZona", pa.int8()),
            ("EsSede", pa.bool_()),
        ]
    )
    return pa.Table.from_pylist(filas, schema=esquema)


def construir_ejecutivos(red: Red) -> pa.Table:
    """Arma la dimensión de ejecutivos, cada uno en una agencia.

    Args:
        red: la red.

    Returns:
        Una fila por ejecutivo.
    """
    parejas = sorted(
        {
            (int(clave), agencia)
            for claves in red.ejecutivos
            for agencia in range(1, len(claves))
            for clave in claves[agencia]
        }
    )
    return pa.table(
        {
            "IdEjecutivo": pa.array([clave for clave, _ in parejas], pa.int16()),
            "CodigoEjecutivo": pa.array([f"EJ{clave:04d}" for clave, _ in parejas]),
            "IdAgencia": pa.array([agencia for _, agencia in parejas], pa.int16()),
        }
    )


def construir_catalogos(calibracion: Calibracion) -> dict[str, pa.Table]:
    """Arma las dimensiones de pocos miembros: producto, segmento, rubro y escenario.

    Args:
        calibracion: la calibración.

    Returns:
        Cada tabla por su nombre.
    """
    nombres = [producto["nombre"] for producto in calibracion.productos]
    descripciones = [producto["descripcion"] for producto in calibracion.productos]
    producto = pa.table(
        {
            "IdProducto": pa.array(range(1, len(nombres) + 2), pa.int8()),
            "NombreProducto": pa.array([*nombres, SIN_PRODUCTO]),
            "DescripcionProducto": pa.array([*descripciones, "Gasto que no es de un producto"]),
        }
    )
    segmento = pa.table(
        {
            "IdSegmento": pa.array(range(1, len(SEGMENTOS) + 1), pa.int8()),
            "NombreSegmento": pa.array(SEGMENTOS),
        }
    )
    columnas = list(zip(*RUBROS, strict=True))
    rubro = pa.table(
        {
            "IdRubro": pa.array(range(1, len(RUBROS) + 1), pa.int8()),
            "CodigoRubro": pa.array(columnas[0]),
            "NombreRubro": pa.array(columnas[1]),
            "Signo": pa.array(columnas[2], pa.int8()),
            "Tipo": pa.array(columnas[3]),
            "EsTotal": pa.array(columnas[4], pa.bool_()),
            "NivelTotal": pa.array(columnas[5], pa.int8()),
            "EsSaldo": pa.array(columnas[6], pa.bool_()),
        }
    )
    escenario = pa.table(
        {
            "IdEscenario": pa.array([ID_AC, ID_PL, ID_FC], pa.int8()),
            "CodigoEscenario": pa.array([codigo for codigo, _ in ESCENARIOS]),
            "NombreEscenario": pa.array([nombre for _, nombre in ESCENARIOS]),
        }
    )
    return {"producto": producto, "segmento": segmento, "rubro": rubro, "escenario": escenario}
