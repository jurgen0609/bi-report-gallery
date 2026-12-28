"""Limpia el origen de la mina y reconstruye sus estados y ciclos para contrastarlos.

Entradas  : la carpeta del origen tal como llegó: lecturas, control, paradas y catálogos (spec,
            sección 11). No lee nada de la simulación.
Salidas   : las tablas ``estado`` y ``ciclo`` con la forma de las del sector, y las cuentas de lo
            recibido y de cada error detectado.
"""

import gzip
import json
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from itertools import groupby
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from generadores.mineria import dimensiones as dim
from generadores.mineria.hechos import ESQUEMA_ESTADO, a_minutos, armar_esquema_ciclo
from generadores.mineria.parametros import SEGUNDOS_POR_DECIMA

TOLVA_LLENA_T = 205
CARGA_MAXIMA_T = 400
SEGUNDOS_POR_HORA = 3600
ILEGIBLE, DESCONOCIDO = "ilegible", "equipo_desconocido"
RELOJ, CARGA_IMPOSIBLE = "reloj", "carga_imposible"


@dataclass(frozen=True)
class Turno:
    """Un turno del catálogo.

    Attributes:
        id: clave del turno.
        carpeta: nombre de su carpeta, como ``2026-09-30_A``.
        inicio: fecha y hora en que empieza.
        fin: fecha y hora en que termina.
    """

    id: int
    carpeta: str
    inicio: datetime
    fin: datetime


@dataclass
class Intervalo:
    """Tiempo seguido de un equipo con la misma causa, zona y parada.

    Attributes:
        causa: nombre de la causa.
        zona: frente, rampa, destino o estacionamiento.
        inicio: segundos desde el inicio del turno.
        fin: segundos desde el inicio del turno.
        parada: el mensaje vigente de la parada que lo causa, o vacío.
        carga_util: toneladas en la tolva en su primera lectura.
    """

    causa: str
    zona: str
    inicio: int
    fin: int
    parada: Mapping | None
    carga_util: int

    @property
    def segundos(self) -> int:
        """Duración del intervalo."""
        return self.fin - self.inicio

    @property
    def lleno(self) -> bool:
        """Verdadero con la tolva llena."""
        return self.carga_util >= TOLVA_LLENA_T


def leer_lineas(ruta: Path) -> list[str]:
    """Lee un archivo comprimido.

    Args:
        ruta: el archivo.

    Returns:
        Sus líneas.
    """
    return gzip.decompress(ruta.read_bytes()).decode("utf-8").splitlines()


def clasificar(texto: str, turno: Turno, equipos: Iterable[str]) -> tuple[str | None, dict | None]:
    """Aplica las reglas de cuarentena en orden: la línea sale por la primera que incumple.

    Args:
        texto: la línea recibida.
        turno: el turno de su carpeta.
        equipos: códigos del catálogo.

    Returns:
        El motivo de cuarentena y la lectura; sin motivo si la línea se acepta.
    """
    try:
        lectura = json.loads(texto)
    except json.JSONDecodeError:
        return ILEGIBLE, None
    if lectura["CodigoEquipo"] not in equipos:
        return DESCONOCIDO, lectura
    if not turno.inicio <= datetime.fromisoformat(lectura["FechaHora"]) < turno.fin:
        return RELOJ, lectura
    carga = lectura["CargaUtilT"]
    if carga is not None and not 0 <= carga <= CARGA_MAXIMA_T:
        return CARGA_IMPOSIBLE, lectura
    return None, lectura


def depurar_lecturas(
    carpeta: Path, turno: Turno, equipos: Iterable[str], cuentas: Counter[str]
) -> dict[str, list[dict]]:
    """Lee las lecturas de un turno, aparta las inválidas y deja una por equipo y hora de reloj.

    Args:
        carpeta: carpeta de lecturas del turno.
        turno: el turno.
        equipos: códigos del catálogo.
        cuentas: suma lo recibido y cada error detectado.

    Returns:
        Las lecturas aceptadas de cada equipo, en orden de ``FechaHora``.
    """
    aceptadas: dict[str, dict[str, dict]] = defaultdict(dict)
    con_datos: set[tuple[str, str]] = set()
    anterior: dict[str, str] = {}
    # Las horas van antes que el reenvío por su nombre.
    for ruta in sorted(carpeta.glob("*.json.gz")):
        archivo = ruta.name.removesuffix(".json.gz")
        for texto in leer_lineas(ruta):
            cuentas["lecturas"] += 1
            motivo, lectura = clasificar(texto, turno, equipos)
            if motivo:
                cuentas[motivo] += 1
                continue
            equipo, fecha = lectura["CodigoEquipo"], lectura["FechaHora"]
            con_datos.add((equipo, archivo))
            if archivo == "reenvio":
                hora = (datetime.fromisoformat(fecha) - turno.inicio) // timedelta(hours=1) + 1
                cuentas["tardia"] += (equipo, f"hora_{hora:02d}") not in con_datos
                cuentas["desorden"] += fecha < anterior.get(equipo, "")
                anterior[equipo] = fecha
            previa = aceptadas[equipo].get(fecha)
            cuentas["repetida"] += previa is not None
            if previa is None or lectura["Mensaje"] > previa["Mensaje"]:
                aceptadas[equipo][fecha] = lectura
    return {equipo: [ls[fecha] for fecha in sorted(ls)] for equipo, ls in aceptadas.items()}


def depurar_paradas(carpeta: Path, cuentas: Counter[str]) -> dict[str, list[dict]]:
    """Deja de cada parada el mensaje de mayor secuencia.

    Args:
        carpeta: carpeta de paradas del turno.
        cuentas: suma los mensajes, las paradas, las corregidas y las de apertura atrasada.

    Returns:
        Las paradas de cada equipo.
    """
    mensajes: dict[int, list[dict]] = defaultdict(list)
    for ruta in sorted(carpeta.glob("*.json.gz")):
        for texto in leer_lineas(ruta):
            mensaje = json.loads(texto)
            cuentas["mensajes_parada"] += 1
            es_apertura = mensaje["Secuencia"] == 1
            cuentas["aperturas_atrasadas"] += es_apertura and ruta.name.startswith("reenvio")
            mensajes[mensaje["IdParada"]].append(mensaje)
    paradas: dict[str, list[dict]] = defaultdict(list)
    for recibidos in mensajes.values():
        cuentas["paradas"] += 1
        cuentas["paradas_corregidas"] += len({m["IdCausa"] for m in recibidos}) > 1
        vigente = max(recibidos, key=lambda m: m["Secuencia"])
        paradas[vigente["CodigoEquipo"]].append(vigente)
    return paradas


def deducir_causa(tipo: str, lectura: Mapping) -> str:
    """Dice qué hace un equipo sin parada, según su zona, su posición y su tolva.

    Args:
        tipo: ``Pala`` o ``Camión``.
        lectura: la lectura.

    Returns:
        El nombre de la causa.
    """
    en_posicion, zona = lectura["EnPosicion"], lectura["Zona"]
    if tipo == dim.PALA:
        return dim.CARGA if en_posicion else dim.ESPERA_CAMION
    if zona.startswith("Frente"):
        return dim.CARGA if en_posicion else dim.COLA_PALA
    if zona.startswith("Rampa") or zona == "Estacionamiento":
        return dim.ACARREO if lectura["CargaUtilT"] >= TOLVA_LLENA_T else dim.RETORNO
    return dim.DESCARGA if en_posicion else dim.COLA_DESTINO


def armar_intervalos(
    lecturas: Sequence[Mapping],
    paradas: Sequence[Mapping],
    tipo: str,
    causas: Mapping[int, str],
    inicio_turno: datetime,
) -> list[Intervalo]:
    """Junta las lecturas seguidas de un equipo en intervalos de estado.

    Args:
        lecturas: lecturas aceptadas del equipo en el turno, en orden.
        paradas: paradas vigentes del equipo en el turno.
        tipo: ``Pala`` o ``Camión``.
        causas: nombre de cada causa por su clave.
        inicio_turno: inicio del turno.

    Returns:
        Los intervalos; el último termina al final de la última hora recibida.
    """
    intervalos: list[Intervalo] = []
    clave_anterior = None
    segundo = 0
    for lectura in lecturas:
        fecha = lectura["FechaHora"]
        segundo = int((datetime.fromisoformat(fecha) - inicio_turno).total_seconds())
        parada = next(
            (
                p
                for p in paradas
                if p["FechaHoraInicio"] <= fecha
                and (p["FechaHoraFin"] is None or fecha < p["FechaHoraFin"])
            ),
            None,
        )
        causa = causas[parada["IdCausa"]] if parada else deducir_causa(tipo, lectura)
        clave = (causa, lectura["Zona"], parada and parada["IdParada"])
        if clave != clave_anterior:
            # La mina se mueve en décimas de minuto: la primera lectura cae hasta 5 s después.
            inicio = segundo - segundo % SEGUNDOS_POR_DECIMA
            carga = lectura["CargaUtilT"] or 0
            intervalos.append(Intervalo(causa, lectura["Zona"], inicio, 0, parada, carga))
            clave_anterior = clave
    for actual, siguiente in zip(intervalos, intervalos[1:], strict=False):
        actual.fin = siguiente.inicio
    intervalos[-1].fin = (segundo // SEGUNDOS_POR_HORA + 1) * SEGUNDOS_POR_HORA
    return intervalos


def sumar_minutos(intervalos: Iterable[Intervalo], causa: str) -> Decimal:
    """Suma el tiempo de una causa.

    Args:
        intervalos: los intervalos.
        causa: nombre de la causa.

    Returns:
        Los minutos, con un decimal.
    """
    segundos = sum(i.segundos for i in intervalos if i.causa == causa)
    return a_minutos(segundos // SEGUNDOS_POR_DECIMA)


def armar_ciclo(
    antes: Sequence[Intervalo],
    lleno: Sequence[Intervalo],
    despues: Sequence[Intervalo],
    turno: Turno,
) -> dict:
    """Arma un ciclo a partir del periodo con la tolva llena y los que lo rodean.

    Args:
        antes: intervalos vacíos que lo preceden: llegada, cola y carga.
        lleno: intervalos con la tolva llena.
        despues: intervalos vacíos que lo siguen; vacío si el turno termina antes.
        turno: el turno.

    Returns:
        El ciclo, con el código de su pala y sin las claves de las dimensiones.
    """

    def fechar(segundos: int | None) -> datetime | None:
        return None if segundos is None else turno.inicio + timedelta(seconds=segundos)

    cargas = [i for i in antes if i.causa == dim.CARGA]
    llegada_pala = max(i.fin for i in antes if i.zona.startswith(("Rampa", "Estacionamiento")))
    llegada_destino = next(
        (i.inicio for i in lleno if not i.zona.startswith(("Rampa", "Frente"))), None
    )
    fin_turno = int((turno.fin - turno.inicio).total_seconds())
    fin_descarga = lleno[-1].fin if lleno[-1].fin < fin_turno else None
    descargo = fin_descarga is not None
    # El retorno está completo si el camión volvió a un frente.
    volvio = any(i.zona.startswith("Frente") for i in despues)
    return {
        "Pala": cargas[-1].zona.removeprefix("Frente "),
        "IdTurno": turno.id,
        "IdHora": fin_descarga // SEGUNDOS_POR_HORA + 1 if descargo else None,
        "FechaHoraLlegadaPala": fechar(llegada_pala),
        "FechaHoraInicioCarga": fechar(cargas[0].inicio),
        "FechaHoraFinCarga": fechar(lleno[0].inicio),
        "FechaHoraLlegadaDestino": fechar(llegada_destino),
        "FechaHoraFinDescarga": fechar(fin_descarga),
        "MinutosColaPala": sumar_minutos(antes, dim.COLA_PALA),
        "MinutosCarga": sumar_minutos(antes, dim.CARGA),
        "MinutosAcarreo": None if llegada_destino is None else sumar_minutos(lleno, dim.ACARREO),
        "MinutosColaDestino": sumar_minutos(lleno, dim.COLA_DESTINO) if descargo else None,
        "MinutosDescarga": sumar_minutos(lleno, dim.DESCARGA) if descargo else None,
        "MinutosRetorno": sumar_minutos(despues, dim.RETORNO) if volvio else None,
        "Toneladas": max(i.carga_util for i in lleno) if descargo else 0,
    }


def armar_ciclos(intervalos: Sequence[Intervalo], turno: Turno) -> list[dict]:
    """Arma los ciclos de un camión: uno por cada periodo con la tolva llena.

    Args:
        intervalos: intervalos del camión en el turno, en orden. El turno empieza con la tolva
            vacía.
        turno: el turno.

    Returns:
        Los ciclos, en orden.
    """
    periodos = [(lleno, list(grupo)) for lleno, grupo in groupby(intervalos, lambda i: i.lleno)]
    return [
        armar_ciclo(
            periodos[posicion - 1][1],
            grupo,
            periodos[posicion + 1][1] if posicion + 1 < len(periodos) else [],
            turno,
        )
        for posicion, (lleno, grupo) in enumerate(periodos)
        if lleno
    ]


def leer_catalogo(carpeta: Path, tabla: str) -> list[dict]:
    """Lee un catálogo del origen.

    Args:
        carpeta: carpeta del origen.
        tabla: nombre del catálogo.

    Returns:
        Sus filas.
    """
    return pq.read_table(carpeta / "catalogos" / f"{tabla}.parquet").to_pylist()


class Reconstruccion:
    """Recorre los turnos del origen y acumula estados, ciclos y cuentas."""

    def __init__(self, carpeta: Path) -> None:
        """Lee los catálogos.

        Args:
            carpeta: carpeta del origen.
        """
        self.carpeta = carpeta
        self.turnos = [
            Turno(
                t["IdTurno"],
                f"{t['Fecha']:%Y-%m-%d}_{t['Letra']}",
                t["FechaHoraInicio"],
                t["FechaHoraFin"],
            )
            for t in leer_catalogo(carpeta, "turno")
        ]
        self.equipos = {e["CodigoEquipo"]: e for e in leer_catalogo(carpeta, "equipo")}
        causas = leer_catalogo(carpeta, "causa")
        self.causas = {c["NombreCausa"]: c for c in causas}
        self.nombres_causa = {c["IdCausa"]: c["NombreCausa"] for c in causas}
        self.destinos = {r["IdPala"]: r["IdDestino"] for r in leer_catalogo(carpeta, "ruta")}
        self.estados: list[dict] = []
        self.ciclos: list[dict] = []
        self.cuentas: Counter[str] = Counter()

    def _sumar_estados(self, turno: Turno, equipo: Mapping, intervalos: list[Intervalo]) -> None:
        for intervalo in intervalos:
            causa = self.causas[intervalo.causa]
            previsto = intervalo.parada and intervalo.parada["FechaHoraFinPrevisto"]
            self.estados.append(
                {
                    "IdTurno": turno.id,
                    "IdEquipo": equipo["IdEquipo"],
                    "IdCategoria": causa["IdCategoria"],
                    "IdCausa": causa["IdCausa"],
                    "Lugar": intervalo.zona,
                    "FechaHoraInicio": turno.inicio + timedelta(seconds=intervalo.inicio),
                    "FechaHoraFin": turno.inicio + timedelta(seconds=intervalo.fin),
                    "FechaHoraFinPrevisto": previsto and datetime.fromisoformat(previsto),
                    "Minutos": a_minutos(intervalo.segundos // SEGUNDOS_POR_DECIMA),
                }
            )

    def _sumar_ciclos(self, turno: Turno, equipo: Mapping, intervalos: list[Intervalo]) -> None:
        for ciclo in armar_ciclos(intervalos, turno):
            pala = self.equipos[ciclo.pop("Pala")]["IdEquipo"]
            self.ciclos.append(
                {
                    **ciclo,
                    "IdEquipo": equipo["IdEquipo"],
                    "IdPala": pala,
                    "IdDestino": self.destinos[pala],
                    "Material": equipo["Material"],
                }
            )

    def procesar(self, turno: Turno) -> None:
        """Limpia un turno y suma sus estados y ciclos.

        Args:
            turno: el turno.
        """
        lecturas = depurar_lecturas(
            self.carpeta / "lecturas" / turno.carpeta, turno, self.equipos, self.cuentas
        )
        paradas = depurar_paradas(self.carpeta / "paradas" / turno.carpeta, self.cuentas)
        for ruta in sorted((self.carpeta / "control" / turno.carpeta).glob("*.json.gz")):
            self.cuentas["control"] += sum(json.loads(t)["Lecturas"] for t in leer_lineas(ruta))
        for codigo, equipo in self.equipos.items():
            intervalos = armar_intervalos(
                lecturas[codigo],
                paradas.get(codigo, []),
                equipo["Tipo"],
                self.nombres_causa,
                turno.inicio,
            )
            self.cuentas["aceptadas"] += len(lecturas[codigo])
            self._sumar_estados(turno, equipo, intervalos)
            if equipo["Tipo"] == dim.CAMION:
                self._sumar_ciclos(turno, equipo, intervalos)


def reconstruir(carpeta: Path) -> tuple[pa.Table, pa.Table, Counter[str]]:
    """Limpia todo el origen y reconstruye los hechos.

    Args:
        carpeta: carpeta del origen.

    Returns:
        La tabla de estados, la de ciclos y las cuentas.
    """
    reconstruccion = Reconstruccion(carpeta)
    for turno in reconstruccion.turnos:
        reconstruccion.procesar(turno)
    return (
        pa.Table.from_pylist(reconstruccion.estados, schema=ESQUEMA_ESTADO),
        pa.Table.from_pylist(reconstruccion.ciclos, schema=armar_esquema_ciclo()),
        reconstruccion.cuentas,
    )
