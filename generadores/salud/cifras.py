"""Calcula las cifras de control C1 a C8 y C11 a C24 desde los datos limpios.

C9 (seguridad) y C10 (las dos copias) se prueban contra el modelo, en el bloque 5. Las cifras de
igualdad cuentan sus descuadres, que tienen que ser 0.

Entradas  : las tablas limpias y las cargas del sector, y los parámetros.
Salidas   : cada cifra por su código, y la revisión de los rangos firmados.
"""

from collections import Counter
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pyarrow as pa

from generadores.salud import reglas
from generadores.salud.calidad import revisar_cargas
from generadores.salud.parametros import Parametros

MESES_ELEGIBLES_DESDE = date(2025, 1, 31)
PRIMER_MES_CON_VENTANA = date(2022, 12, 31)
MESES_PERMANENCIA = 12
DIAS_VENCIMIENTO = 90
TRAMOS_PRIMER_ANIO = (1, 2)
ID_NO_DECLARADO = 7
# Grupo de la acción que no es un motivo: las salidas del primer año.
GRUPO_PRIMER_ANIO = 6
MOTIVOS_CON_ACCION = 5
MEDICINA = 1
UCI = 4


def redondear(valor: Fraction, decimales: int = 2) -> Decimal:
    """Convierte una fracción exacta en decimal.

    Args:
        valor: la fracción.
        decimales: decimales del resultado.

    Returns:
        El decimal redondeado hacia el par más lejano de cero.
    """
    unidad = Decimal(1).scaleb(-decimales)
    return (Decimal(valor.numerator) / valor.denominator).quantize(unidad, ROUND_HALF_UP)


class Datos:
    """Filas limpias del sector y las consultas que comparten las cifras."""

    def __init__(self, parametros: Parametros, tablas: Mapping[str, pa.Table]) -> None:
        """Carga las filas.

        Args:
            parametros: los parámetros.
            tablas: ``persona``, ``contrato``, ``plaza`` y las ``carga_*``.
        """
        sector = parametros["sector"]
        self.parametros = parametros
        self.personas = tablas["persona"].to_pylist()
        self.contratos = tablas["contrato"].to_pylist()
        self.plazas = tablas["plaza"].to_pylist()
        self.tablas = tablas
        self.apertura = sector["apertura"]
        self.corte = sector["corte"]
        self.cierres = reglas.listar_cierres(sector["primer_mes"], self.corte)
        self.servicios = range(1, len(parametros["servicio"]) + 1)

    def listar_salidas(self, cierre: date, servicio: int | None = None) -> list[dict]:
        """Lista las salidas de la ventana que termina en un cierre.

        Args:
            cierre: fin de mes.
            servicio: clave del servicio, o vacío para el hospital.

        Returns:
            Las filas de las personas que salieron.
        """
        return [
            p
            for p in self.personas
            if reglas.esta_en_ventana(p["FechaSalida"], cierre)
            and (servicio is None or p["IdServicio"] == servicio)
        ]

    def contar_dotacion(self, cierre: date, servicio: int | None = None) -> int:
        """Cuenta las personas vigentes en un cierre.

        Args:
            cierre: fin de mes.
            servicio: clave del servicio, o vacío para el hospital.

        Returns:
            La dotación.
        """
        return sum(
            1
            for p in self.personas
            if reglas.esta_vigente(p["FechaIngreso"], p["FechaSalida"], cierre)
            and (servicio is None or p["IdServicio"] == servicio)
        )

    def medir_rotacion(self, cierre: date, servicio: int | None = None) -> Fraction:
        """Mide salidas de la ventana sobre el promedio de sus 12 dotaciones.

        Args:
            cierre: fin de mes.
            servicio: clave del servicio, o vacío para el hospital.

        Returns:
            La rotación en partes por 100.
        """
        inicio = reglas.restar_anios_de_cierre(cierre, 1)
        meses = reglas.listar_cierres(inicio + timedelta(days=1), cierre)
        dotaciones = sum(self.contar_dotacion(mes, servicio) for mes in meses)
        return Fraction(len(self.listar_salidas(cierre, servicio)) * 100 * len(meses), dotaciones)

    def listar_ingresos(self, cierre: date) -> list[dict]:
        """Lista las personas que ingresaron en la ventana que termina en un cierre.

        Args:
            cierre: fin de mes.

        Returns:
            El grupo de ingreso.
        """
        return [p for p in self.personas if reglas.esta_en_ventana(p["FechaIngreso"], cierre)]

    def medir_permanencia(self, cierre: date, meses: int) -> Fraction:
        """Mide cuántos de cada 100 del grupo de ingreso seguían a los meses indicados.

        Args:
            cierre: fin de mes que se lee; el grupo ingresó en la ventana de 12 meses antes.
            meses: meses cumplidos.

        Returns:
            La permanencia en partes por 100.
        """
        grupo = self.listar_ingresos(reglas.restar_anios_de_cierre(cierre, 1))
        siguen = sum(
            reglas.sigue_al_mes(p["FechaIngreso"], p["FechaSalida"], meses) for p in grupo
        )
        return Fraction(siguen * 100, len(grupo))


def contar_primer_anio(salidas: list[dict]) -> int:
    """Cuenta las salidas de quien no cumplió 12 meses.

    Args:
        salidas: filas de personas que salieron.

    Returns:
        Las salidas de los dos primeros tramos.
    """
    return sum(
        reglas.ubicar_tramo(p["FechaIngreso"], p["FechaSalida"]) in TRAMOS_PRIMER_ANIO
        for p in salidas
    )


def cuadrar_dotacion(datos: Datos) -> int:
    """C1: cuenta los meses y celdas en que la dotación no sale de la anterior.

    Args:
        datos: las filas.

    Returns:
        Los descuadres, por servicio y grupo.
    """
    ingresos: Counter = Counter()
    salidas: Counter = Counter()
    vigentes: Counter = Counter()
    for p in datos.personas:
        celda = (p["IdServicio"], p["IdGrupo"])
        if p["FechaIngreso"] > datos.apertura:
            ingresos[celda, reglas.cerrar_mes(p["FechaIngreso"])] += 1
        if p["FechaSalida"] is not None:
            salidas[celda, reglas.cerrar_mes(p["FechaSalida"])] += 1
        for cierre in [datos.apertura, *datos.cierres]:
            if reglas.esta_vigente(p["FechaIngreso"], p["FechaSalida"], cierre):
                vigentes[celda, cierre] += 1
    celdas = {celda for celda, _ in vigentes}
    cierres = [datos.apertura, *datos.cierres]
    return sum(
        vigentes[celda, actual]
        != vigentes[celda, anterior] + ingresos[celda, actual] - salidas[celda, actual]
        for celda in celdas
        for anterior, actual in zip(cierres, cierres[1:], strict=False)
    )


def cuadrar_motivos(datos: Datos) -> int:
    """C2: cuenta las ventanas en que motivos o tramos no suman las salidas.

    Args:
        datos: las filas.

    Returns:
        Los descuadres.
    """
    motivos = range(1, len(datos.parametros["motivo"]) + 1)
    descuadres = 0
    for cierre in [c for c in datos.cierres if c >= PRIMER_MES_CON_VENTANA]:
        salidas = datos.listar_salidas(cierre)
        por_motivo = Counter(p["IdMotivo"] for p in salidas)
        por_tramo = Counter(
            reglas.ubicar_tramo(p["FechaIngreso"], p["FechaSalida"]) for p in salidas
        )
        descuadres += sum(por_motivo[m] for m in motivos) != len(salidas)
        descuadres += sum(por_tramo.values()) != len(salidas)
    return descuadres


def cuadrar_permanencia(datos: Datos) -> int:
    """C4: la permanencia no sube y lo que falta al mes 12 son salidas del primer año.

    Args:
        datos: las filas.

    Returns:
        Los descuadres en los grupos de ingreso de los meses elegibles.
    """
    descuadres = 0
    for cierre in [c for c in datos.cierres if c >= MESES_ELEGIBLES_DESDE]:
        for anios in (1, 2):
            grupo = datos.listar_ingresos(reglas.restar_anios_de_cierre(cierre, anios))
            siguen = [
                sum(reglas.sigue_al_mes(p["FechaIngreso"], p["FechaSalida"], k) for p in grupo)
                for k in range(MESES_PERMANENCIA + 1)
            ]
            descuadres += sum(a < b for a, b in zip(siguen, siguen[1:], strict=False))
            fuera = [p for p in grupo if p["FechaSalida"] is not None]
            descuadres += len(grupo) - siguen[MESES_PERMANENCIA] != contar_primer_anio(fuera)
    return descuadres


def cuadrar_plazas(datos: Datos) -> int:
    """C5: las plazas abiertas salen de las anteriores y las cubiertas son los ingresos.

    Args:
        datos: las filas.

    Returns:
        Los descuadres por mes, servicio y grupo.
    """
    celdas = {(p["IdServicio"], p["IdGrupo"]) for p in datos.plazas}
    cierres = [datos.apertura, *datos.cierres]
    descuadres = 0
    for servicio, grupo in celdas:
        plazas = [p for p in datos.plazas if (p["IdServicio"], p["IdGrupo"]) == (servicio, grupo)]
        ingresos = [
            p["FechaIngreso"]
            for p in datos.personas
            if (p["IdServicio"], p["IdGrupo"]) == (servicio, grupo)
        ]
        for anterior, actual in zip(cierres, cierres[1:], strict=False):
            abiertas = [
                sum(
                    reglas.esta_abierta(p["FechaApertura"], p["FechaCobertura"], f) for p in plazas
                )
                for f in (anterior, actual)
            ]
            nuevas = sum(anterior < p["FechaApertura"] <= actual for p in plazas)
            cubiertas = sum(
                anterior < p["FechaCobertura"] <= actual for p in plazas if p["FechaCobertura"]
            )
            entran = sum(anterior < fecha <= actual for fecha in ingresos)
            descuadres += (abiertas[1] != abiertas[0] + nuevas - cubiertas) + (cubiertas != entran)
    return descuadres


def listar_contratos_vigentes(datos: Datos, cierre: date) -> list[tuple[dict, dict]]:
    """Cruza cada persona vigente con sus contratos vigentes en un cierre.

    Args:
        datos: las filas.
        cierre: fin de mes.

    Returns:
        ``(persona, contrato)`` de cada contrato vigente.
    """
    personas = {
        p["CodigoPersona"]: p
        for p in datos.personas
        if reglas.esta_vigente(p["FechaIngreso"], p["FechaSalida"], cierre)
    }
    return [
        (persona, c)
        for c in datos.contratos
        if (persona := personas.get(c["CodigoPersona"]))
        and reglas.es_contrato_vigente(
            c["FechaInicio"],
            reglas.calcular_fin_efectivo(c["FechaVencimiento"], persona["FechaSalida"]),
            cierre,
        )
    ]


def cuadrar_contratos(datos: Datos) -> int:
    """C6: cada persona vigente tiene exactamente un contrato vigente en cada cierre.

    Args:
        datos: las filas.

    Returns:
        Las personas y cierres que no cumplen.
    """
    descuadres = 0
    for cierre in [datos.apertura, *datos.cierres]:
        por_persona = Counter(
            persona["CodigoPersona"] for persona, _ in listar_contratos_vigentes(datos, cierre)
        )
        sin_uno = datos.contar_dotacion(cierre) - len(por_persona)
        descuadres += sin_uno + sum(total > 1 for total in por_persona.values())
    return descuadres


def calcular_costo_salida(parametros: Parametros, grupo: dict) -> int:
    """Suma selección, sobretiempo e inducción de una salida (sección 9).

    Args:
        parametros: los parámetros.
        grupo: fila de ``grupo`` de los parámetros.

    Returns:
        El costo en soles.

    Raises:
        ValueError: si el costo no es un número entero de soles.
    """
    costo = parametros["costo"]
    hora = Fraction(grupo["sueldo"], costo["horas_mes"])
    sobretiempo = (
        costo["dias_estandar"] * costo["horas_dia"] * hora * Fraction(costo["recargo_pct"], 100)
    )
    menor_rendimiento = (
        grupo["meses_induccion"]
        * Fraction(costo["rendimiento_induccion_pct"], 100)
        * grupo["sueldo"]
    )
    induccion = menor_rendimiento + grupo["horas_tutor"] * hora
    total = grupo["seleccion"] + sobretiempo + induccion
    if total.denominator != 1:
        raise ValueError(f"Costo inválido en {grupo['nombre']}: {total}")
    return int(total)


def calcular_igualdad(datos: Datos) -> dict[str, int | Decimal]:
    """Calcula C1 a C7.

    Args:
        datos: las filas.

    Returns:
        Cada cifra con sus descuadres.
    """
    enfermeras, tecnicos = (
        calcular_costo_salida(datos.parametros, g) for g in datos.parametros["grupo"]
    )
    salidas = Counter(p["IdGrupo"] for p in datos.listar_salidas(datos.corte))
    elegibles = [c for c in datos.cierres if c >= MESES_ELEGIBLES_DESDE]
    return {
        "c01_dotacion_descuadres": cuadrar_dotacion(datos),
        "c02_motivos_tramos_descuadres": cuadrar_motivos(datos),
        **{f"c03_rotacion_{c:%Y_%m}_pct": redondear(datos.medir_rotacion(c)) for c in elegibles},
        "c04_permanencia_descuadres": cuadrar_permanencia(datos),
        "c05_plazas_descuadres": cuadrar_plazas(datos),
        "c06_contratos_descuadres": cuadrar_contratos(datos),
        "c07_costo_salida_enfermera": enfermeras,
        "c07_costo_salida_tecnico": tecnicos,
        "c22_costo_estimado": salidas[1] * enfermeras + salidas[2] * tecnicos,
    }


def calcular_errores(datos: Datos) -> dict[str, int]:
    """C8: lo que las reglas detectan en las cargas.

    Args:
        datos: las filas.

    Returns:
        Las filas por regla y las que quedan en cuarentena en la última carga.
    """
    revision = revisar_cargas(
        datos.parametros,
        datos.tablas["carga_persona"].to_pylist(),
        datos.tablas["carga_contrato"].to_pylist(),
        datos.tablas["carga_plaza"].to_pylist(),
    )
    return {
        **{f"c08_errores_r{n}": revision.detectados[f"R{n}"] for n in (1, 2, 3, 4, 5, 7, 8)},
        "c08_cuarentena_ultima_carga": revision.cuarentena[datos.corte],
    }


def elegir_grupo_accion(salidas: list[dict]) -> int:
    """Elige el grupo mayor entre los motivos con acción y las salidas del primer año.

    Args:
        salidas: salidas de un servicio.

    Returns:
        La clave del motivo, o 6 para el primer año; en un empate, el primero.
    """
    motivos = Counter(p["IdMotivo"] for p in salidas)
    grupos = [motivos[m] for m in range(1, MOTIVOS_CON_ACCION + 1)]
    grupos.append(contar_primer_anio(salidas))
    return grupos.index(max(grupos)) + 1


def calcular_foco(datos: Datos, de_mas: Mapping[int, int]) -> dict[str, int]:
    """C24: los servicios que van en el foco y el grupo de su acción.

    Args:
        datos: las filas.
        de_mas: salidas de más por servicio.

    Returns:
        Por cada posición, el servicio y el grupo; 0 si no hay.
    """
    foco = datos.parametros["foco"]
    entran = [
        s
        for s in datos.servicios
        if de_mas[s] > 0 and len(datos.listar_salidas(datos.corte, s)) >= foco["minimo_salidas"]
    ]
    entran.sort(key=lambda s: (-de_mas[s], s))
    cifras = {}
    for posicion in range(1, foco["servicios"] + 1):
        servicio = entran[posicion - 1] if posicion <= len(entran) else 0
        grupo = elegir_grupo_accion(datos.listar_salidas(datos.corte, servicio)) if servicio else 0
        cifras[f"c24_foco_{posicion}_servicio"] = servicio
        cifras[f"c24_foco_{posicion}_grupo"] = grupo
    return cifras


def calcular_por_periodo(datos: Datos, cierre: date, sufijo: str) -> dict[str, int | Decimal]:
    """Calcula las cifras que se comparan con el año anterior.

    Args:
        datos: las filas.
        cierre: fin de la ventana.
        sufijo: vacío para el año actual o ``_anterior``.

    Returns:
        C12, C13 y C16 a C19.
    """
    salidas = datos.listar_salidas(cierre)
    cubiertas = [
        (p["FechaCobertura"] - p["FechaApertura"]).days
        for p in datos.plazas
        if reglas.esta_en_ventana(p["FechaCobertura"], cierre)
    ]
    return {
        f"c12_salidas{sufijo}": len(salidas),
        f"c13_rotacion{sufijo}_pct": redondear(datos.medir_rotacion(cierre)),
        f"c16_salidas_primer_anio{sufijo}": contar_primer_anio(salidas),
        f"c17_permanencia_mes_3{sufijo}": redondear(datos.medir_permanencia(cierre, 3), 1),
        f"c18_permanencia_mes_12{sufijo}": redondear(datos.medir_permanencia(cierre, 12), 1),
        f"c19_dias_cobertura{sufijo}": redondear(Fraction(sum(cubiertas), len(cubiertas)), 1),
    }


def calcular_servicios(datos: Datos) -> dict[str, int | Decimal]:
    """Calcula las cifras por servicio: C14, C15, C20 y C24.

    Args:
        datos: las filas.

    Returns:
        Las salidas de más, las rotaciones, las plazas y el foco.
    """
    anterior = reglas.restar_anios_de_cierre(datos.corte, 1)
    de_mas = {
        s: len(datos.listar_salidas(datos.corte, s)) - len(datos.listar_salidas(anterior, s))
        for s in datos.servicios
    }
    rotacion = {s: datos.medir_rotacion(datos.corte, s) for s in datos.servicios}
    abiertas = Counter(
        p["IdServicio"]
        for p in datos.plazas
        if reglas.esta_abierta(p["FechaApertura"], p["FechaCobertura"], datos.corte)
    )
    otros_que = {
        servicio: [s for s in datos.servicios if s != servicio] for servicio in (MEDICINA, UCI)
    }
    return {
        "c14_salidas_de_mas_hospital": sum(de_mas.values()),
        "c14_salidas_de_mas_medicina": de_mas[MEDICINA],
        "c14_salidas_de_mas_mayor_de_otros": max(de_mas[s] for s in otros_que[MEDICINA]),
        "c15_rotacion_uci_pct": redondear(rotacion[UCI]),
        "c15_rotacion_mayor_de_otros_pct": redondear(max(rotacion[s] for s in otros_que[UCI])),
        "c15_salidas_de_mas_uci": de_mas[UCI],
        "c20_plazas_abiertas": sum(abiertas.values()),
        "c20_plazas_abiertas_medicina": abiertas[MEDICINA],
        "c20_plazas_abiertas_mayor_de_otros": max(abiertas[s] for s in otros_que[MEDICINA]),
        **calcular_foco(datos, de_mas),
    }


def calcular_cifras(
    parametros: Parametros, tablas: Mapping[str, pa.Table]
) -> dict[str, int | Decimal]:
    """Calcula todas las cifras de control del sector.

    Args:
        parametros: los parámetros.
        tablas: las tablas finales.

    Returns:
        Cada cifra por su código.
    """
    datos = Datos(parametros, tablas)
    hasta = datos.corte + timedelta(days=DIAS_VENCIMIENTO)
    salidas = datos.listar_salidas(datos.corte)
    no_declarado = sum(p["IdMotivo"] == ID_NO_DECLARADO for p in salidas)
    por_vencer = sum(
        1
        for _, c in listar_contratos_vigentes(datos, datos.corte)
        if c["FechaVencimiento"] is not None and datos.corte < c["FechaVencimiento"] <= hasta
    )
    return {
        **calcular_igualdad(datos),
        **calcular_errores(datos),
        "c11_dotacion_corte": datos.contar_dotacion(datos.corte),
        **calcular_por_periodo(datos, datos.corte, ""),
        **calcular_por_periodo(datos, reglas.restar_anios_de_cierre(datos.corte, 1), "_anterior"),
        **calcular_servicios(datos),
        "c21_contratos_por_vencer": por_vencer,
        "c23_no_declarado_pct": redondear(Fraction(no_declarado * 100, len(salidas)), 1),
    }


def calcular_rangos(parametros: Parametros) -> dict[str, dict[str, str]]:
    """Expresa los rangos firmados de la spec como texto.

    Args:
        parametros: los parámetros.

    Returns:
        Mínimo y máximo de cada cifra con rango.
    """
    return {
        codigo: {"minimo": str(minimo), "maximo": str(maximo)}
        for codigo, (minimo, maximo) in parametros["rangos"].items()
    }


def evaluar_relaciones(cifras: Mapping[str, int | Decimal], parametros: Parametros) -> list[str]:
    """Revisa las condiciones de C14, C15, C16, C20 y C24 que no son un rango.

    Args:
        cifras: las cifras calculadas.
        parametros: los parámetros.

    Returns:
        Cada condición que no se cumple.
    """
    medicina = cifras["c14_salidas_de_mas_medicina"]
    nombres = [s["nombre"] for s in parametros["servicio"]]
    foco = [
        (nombres.index(servicio) + 1, grupo) for servicio, grupo in parametros["foco"]["esperado"]
    ]
    medido = [
        (cifras[f"c24_foco_{n}_servicio"], cifras[f"c24_foco_{n}_grupo"])
        for n in range(1, len(foco) + 1)
    ]
    condiciones = {
        "C14: Medicina es la que más suma": medicina > cifras["c14_salidas_de_mas_mayor_de_otros"],
        "C14: Medicina suma la mitad del aumento": 2 * medicina
        >= cifras["c14_salidas_de_mas_hospital"],
        "C15: UCI tiene la peor rotación": cifras["c15_rotacion_uci_pct"]
        > cifras["c15_rotacion_mayor_de_otros_pct"],
        "C15: UCI suma menos que Medicina": cifras["c15_salidas_de_mas_uci"] < medicina,
        "C16: más salidas del primer año que antes": cifras["c16_salidas_primer_anio"]
        > cifras["c16_salidas_primer_anio_anterior"],
        "C20: Medicina es la primera en plazas": cifras["c20_plazas_abiertas_medicina"]
        > cifras["c20_plazas_abiertas_mayor_de_otros"],
        f"C24: el foco es {foco} y sale {medido}": medido == foco,
    }
    return [nombre for nombre, cumple in condiciones.items() if not cumple]


def evaluar_rangos(cifras: Mapping[str, int | Decimal], parametros: Parametros) -> list[str]:
    """Revisa las cifras de rango de la sección 10.

    Args:
        cifras: las cifras calculadas.
        parametros: los parámetros.

    Returns:
        Cada cifra fuera de su rango o condición que no se cumple.
    """
    fuera = [
        f"{codigo}: {cifras[codigo]} fuera de {minimo} a {maximo}"
        for codigo, (minimo, maximo) in parametros["rangos"].items()
        if not Decimal(str(minimo)) <= Decimal(cifras[codigo]) <= Decimal(str(maximo))
    ]
    return fuera + evaluar_relaciones(cifras, parametros)
