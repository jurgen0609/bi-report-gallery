"""Escribe lo simulado como lo emitiría la mina: lecturas cada 5 segundos y paradas de despacho.

Entradas  : los Parquet del sector, los parámetros y la semilla.
Salidas   : la carpeta del origen, con lecturas, control y paradas en JSON por turno y hora, los
            ocho errores de la spec (sección 11) y los catálogos en Parquet; y
            ``manifiesto_origen.json``, con las cuentas y las huellas.
Ejecución : la llama ``generadores.mineria``; reescribe la carpeta.
"""

import gzip
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

import pyarrow as pa
import pyarrow.parquet as pq

from generadores.comun.azar import crear_azar
from generadores.comun.salida import NIVEL_ZSTD, VERSION_PARQUET, calcular_sha256
from generadores.mineria import dimensiones as dim
from generadores.mineria import errores as err
from generadores.mineria.parametros import Parametros

NOMBRE_MANIFIESTO = "manifiesto_origen.json"
SEGUNDOS_POR_LECTURA = 5
LECTURAS_POR_TURNO = err.HORAS_POR_TURNO * err.LECTURAS_POR_HORA
# La pala llena la tolva en cuatro pases iguales.
PASES_POR_CARGA = 4
# Fijado porque cambia los bytes de los archivos.
NIVEL_GZIP = 6
CATALOGOS = (
    "turno",
    "hora",
    "equipo",
    "categoria",
    "causa",
    "destino",
    "regla",
    "plan_hora",
)
CAUSAS_DEL_CICLO = (
    dim.CARGA,
    dim.ACARREO,
    dim.DESCARGA,
    dim.RETORNO,
    dim.COLA_PALA,
    dim.COLA_DESTINO,
    dim.ESPERA_CAMION,
)


class Lectura(NamedTuple):
    """Lo que un equipo mide en un instante.

    Attributes:
        zona: la zona, ya como texto JSON.
        en_posicion: si está en el punto de carga o de descarga.
        carga_util: toneladas en la tolva; vacío en las palas.
    """

    zona: str
    en_posicion: bool
    carga_util: int | None


def ubicar(momento: datetime, inicio: datetime) -> int:
    """Devuelve la posición de la primera lectura del turno en un instante o después.

    Args:
        momento: el instante.
        inicio: inicio del turno.

    Returns:
        La posición, desde 0.
    """
    segundos = int((momento - inicio).total_seconds())
    return -(-segundos // SEGUNDOS_POR_LECTURA)


def armar_lecturas(
    estados: Sequence[Mapping],
    ciclos: Sequence[Mapping],
    causas: Mapping[int, str],
    es_pala: bool,
    carga_media: int,
) -> list[Lectura]:
    """Arma las lecturas de un equipo en un turno a partir de sus estados y sus ciclos.

    Args:
        estados: intervalos del equipo en el turno, en orden y sin huecos.
        ciclos: ciclos del camión en el turno; vacío en una pala.
        causas: nombre de cada causa por su clave.
        es_pala: verdadero en una pala, que no mide carga útil.
        carga_media: toneladas de un camión que cierra el turno sin descargar.

    Returns:
        Una lectura cada 5 segundos.
    """
    inicio = estados[0]["FechaHoraInicio"]
    zonas = [""] * LECTURAS_POR_TURNO
    posiciones = [False] * LECTURAS_POR_TURNO
    cargas: list[int | None] = [None if es_pala else 0] * LECTURAS_POR_TURNO
    for estado in estados:
        desde = ubicar(estado["FechaHoraInicio"], inicio)
        hasta = ubicar(estado["FechaHoraFin"], inicio)
        causa = causas[estado["IdCausa"]]
        zona = json.dumps(estado["Lugar"], ensure_ascii=False)
        en_posicion = causa in (dim.CARGA, dim.DESCARGA)
        zonas[desde:hasta] = [zona] * (hasta - desde)
        posiciones[desde:hasta] = [en_posicion] * (hasta - desde)
        if causa == dim.CARGA and not es_pala:
            comienzo = int((estado["FechaHoraInicio"] - inicio).total_seconds())
            duracion = int((estado["FechaHoraFin"] - estado["FechaHoraInicio"]).total_seconds())
            pase = carga_media // PASES_POR_CARGA
            for posicion in range(desde, hasta):
                transcurrido = posicion * SEGUNDOS_POR_LECTURA - comienzo
                cargas[posicion] = pase * (PASES_POR_CARGA * transcurrido // duracion)
    for ciclo in ciclos:
        desde = ubicar(ciclo["FechaHoraFinCarga"], inicio)
        fin = ciclo["FechaHoraFinDescarga"]
        hasta = LECTURAS_POR_TURNO if fin is None else ubicar(fin, inicio)
        # La simulación no da toneladas a un ciclo sin descarga: la tolva lleva la media.
        cargas[desde:hasta] = [ciclo["Toneladas"] or carga_media] * (hasta - desde)
    return [Lectura(*valores) for valores in zip(zonas, posiciones, cargas, strict=True)]


class EmisorTurno:
    """Convierte las lecturas de un turno en las líneas que salen de cada equipo."""

    def __init__(
        self,
        turno: int,
        inicio: datetime,
        lecturas: Mapping[str, Sequence[Lectura]],
        plan: err.PlanLecturas,
    ) -> None:
        """Deja el correlativo de cada equipo en cero.

        Args:
            turno: clave del turno.
            inicio: inicio del turno.
            lecturas: lecturas de cada equipo por su código, en el orden de su clave.
            plan: errores del período.
        """
        self.turno = turno
        self.inicio = inicio
        self.lecturas = lecturas
        self.plan = plan
        self.fechas = [self._fechar(posicion) for posicion in range(LECTURAS_POR_TURNO)]
        self.mensajes: Counter[str] = Counter()
        self.sembrados: Counter[str] = Counter()
        self.por_reenviar: list[tuple[str, range]] = []

    def _fechar(self, posicion: int, dias: int = 0) -> str:
        segundos = posicion * SEGUNDOS_POR_LECTURA
        return (self.inicio + timedelta(days=dias, seconds=segundos)).isoformat()

    def _linea(self, equipo: str, lectura: Lectura, fecha_hora: str) -> str:
        self.mensajes[equipo] += 1
        en_posicion = "true" if lectura.en_posicion else "false"
        carga = "null" if lectura.carga_util is None else lectura.carga_util
        # Se arma a mano: son 6.5 millones de líneas.
        return (
            f'{{"CodigoEquipo":"{equipo}","Mensaje":{self.mensajes[equipo]},'
            f'"FechaHora":"{fecha_hora}","Zona":{lectura.zona},'
            f'"EnPosicion":{en_posicion},"CargaUtilT":{carga}}}'
        )

    def _lineas(self, equipo: str, posiciones: range) -> list[str]:
        lecturas = self.lecturas[equipo]
        return [self._linea(equipo, lecturas[p], self.fechas[p]) for p in posiciones]

    def _danar(self, equipo: str, posicion: int, bloque: err.Bloque) -> str:
        lectura = self.lecturas[equipo][posicion]
        if bloque.tipo == err.RELOJ:
            return self._linea(equipo, lectura, self._fechar(posicion, dias=1))
        if bloque.tipo == err.CARGA_IMPOSIBLE:
            carga = err.CARGAS_IMPOSIBLES_T[bloque.variante % len(err.CARGAS_IMPOSIBLES_T)]
            return self._linea(equipo, lectura._replace(carga_util=carga), self.fechas[posicion])
        linea = self._linea(equipo, lectura, self.fechas[posicion])
        return linea[: len(linea) // 2]

    def _emitir_equipo(self, equipo: str, hora: int) -> list[str]:
        clave = (self.turno, equipo, hora)
        primera = (hora - 1) * err.LECTURAS_POR_HORA
        posiciones = range(primera, primera + err.LECTURAS_POR_HORA)
        if clave in self.plan.tardias:
            invertida = self.plan.tardias[clave]
            self.por_reenviar.append((equipo, posiciones[::-1] if invertida else posiciones))
            self.sembrados["tardia"] += len(posiciones)
            self.sembrados["desorden"] += len(posiciones) - 1 if invertida else 0
            return []
        bloque = self.plan.bloques.get(clave)
        if bloque is None:
            return self._lineas(equipo, posiciones)
        fin = bloque.inicio + bloque.largo
        danadas = posiciones[bloque.inicio : fin]
        self.sembrados[bloque.tipo] += len(danadas)
        antes = self._lineas(equipo, posiciones[: bloque.inicio])
        if bloque.tipo == err.REPETIDA:
            # El equipo vuelve a enviar el bloque, con su correlativo siguiente.
            enviadas = self._lineas(equipo, danadas) + self._lineas(equipo, danadas)
        else:
            enviadas = [self._danar(equipo, posicion, bloque) for posicion in danadas]
            self.por_reenviar.append((equipo, danadas))
        return antes + enviadas + self._lineas(equipo, posiciones[fin:])

    def emitir_hora(self, hora: int) -> list[str]:
        """Arma el archivo de lecturas de una hora.

        Args:
            hora: hora del turno, desde 1.

        Returns:
            Las líneas, por equipo y en orden de envío.
        """
        lineas = [linea for e in self.lecturas for linea in self._emitir_equipo(e, hora)]
        if self.turno in self.plan.turnos_desconocidos and hora == err.HORA_DESCONOCIDA:
            copiado = next(e for e, ls in self.lecturas.items() if ls[0].carga_util is not None)
            primera = (hora - 1) * err.LECTURAS_POR_HORA
            lineas += [
                self._linea(err.CAMION_DESCONOCIDO, self.lecturas[copiado][p], self.fechas[p])
                for p in range(primera, primera + err.LECTURAS_DESCONOCIDAS)
            ]
            self.sembrados["equipo_desconocido"] += err.LECTURAS_DESCONOCIDAS
        return lineas

    def emitir_reenvio(self) -> list[str]:
        """Arma el reenvío del turno: las horas sin cobertura y las que reemplazan a una dañada.

        Returns:
            Las líneas. Se pide después de las doce horas.
        """
        return [linea for equipo, ps in self.por_reenviar for linea in self._lineas(equipo, ps)]


def listar_paradas(estados: Sequence[Mapping], causas: Mapping[int, str]) -> list[dict]:
    """Toma los estados que despacho registra como parada y los numera.

    Args:
        estados: estados de todo el período, ordenados por turno, equipo e inicio.
        causas: nombre de cada causa por su clave.

    Returns:
        Cada parada con su ``IdParada``.
    """
    paradas = [e for e in estados if causas[e["IdCausa"]] not in CAUSAS_DEL_CICLO]
    return [{"IdParada": numero, **parada} for numero, parada in enumerate(paradas, start=1)]


def armar_mensajes(
    paradas: Sequence[Mapping],
    inicios: Mapping[int, datetime],
    codigos: Mapping[int, str],
    corregidas: set[int],
    atrasadas: set[int],
) -> dict[tuple[int, str], list[str]]:
    """Arma los mensajes de despacho: apertura, cierre y, en algunas, la corrección de causa.

    Args:
        paradas: las paradas numeradas.
        inicios: inicio de cada turno por su clave.
        codigos: código de cada equipo por su clave.
        corregidas: paradas que salen con la causa mal digitada y luego se corrigen.
        atrasadas: paradas cuya apertura llega en el reenvío.

    Returns:
        Las líneas de cada archivo, por turno y nombre.
    """
    archivos: dict[tuple[int, str], list[str]] = defaultdict(list)

    def nombrar_hora(turno: int, momento: datetime) -> str:
        return f"hora_{(momento - inicios[turno]) // timedelta(hours=1) + 1:02d}"

    for parada in paradas:
        turno, numero = parada["IdTurno"], parada["IdParada"]
        inicio, fin = parada["FechaHoraInicio"], parada["FechaHoraFin"]
        previsto = parada["FechaHoraFinPrevisto"]
        causa = parada["IdCausa"]
        digitada = err.CAUSA_CONFUNDIDA[causa] if numero in corregidas else causa
        mensaje = {
            "IdParada": numero,
            "Secuencia": 1,
            "CodigoEquipo": codigos[parada["IdEquipo"]],
            "IdCausa": digitada,
            "FechaHoraInicio": inicio.isoformat(),
            "FechaHoraFin": None,
            "FechaHoraFinPrevisto": previsto and previsto.isoformat(),
        }
        cierre = {**mensaje, "Secuencia": 2, "FechaHoraFin": fin.isoformat()}
        apertura_en = "reenvio" if numero in atrasadas else nombrar_hora(turno, inicio)
        # Un fin en el borde de la hora pertenece a la hora que termina.
        cierre_en = nombrar_hora(turno, fin - timedelta(seconds=1))
        envios = [(apertura_en, mensaje), (cierre_en, cierre)]
        if numero in corregidas:
            envios.append(("reenvio", {**cierre, "Secuencia": 3, "IdCausa": causa}))
        for archivo, contenido in envios:
            archivos[turno, archivo].append(json.dumps(contenido, separators=(",", ":")))
    return archivos


def escribir_lineas(ruta: Path, lineas: Iterable[str]) -> int:
    """Escribe un archivo comprimido con los mismos bytes en cada corrida y en cada sistema.

    Args:
        ruta: destino; su carpeta se crea.
        lineas: un registro por línea.

    Returns:
        La cantidad de líneas.
    """
    lineas = list(lineas)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # Sin nombre ni fecha en la cabecera del gzip: cambiarían los bytes en cada corrida.
    with (
        ruta.open("wb") as archivo,
        gzip.GzipFile("", "wb", NIVEL_GZIP, archivo, mtime=0) as comprimido,
    ):
        comprimido.write(("\n".join(lineas) + "\n").encode("utf-8"))
    return len(lineas)


def leer_filas(carpeta: Path, tabla: str) -> list[dict]:
    """Lee una tabla del sector.

    Args:
        carpeta: carpeta de los Parquet.
        tabla: nombre de la tabla.

    Returns:
        Sus filas.
    """
    return pq.read_table(carpeta / f"{tabla}.parquet").to_pylist()


def agrupar_por_turno_y_equipo(filas: Iterable[dict]) -> dict[tuple[int, int], list[dict]]:
    """Agrupa filas de un hecho sin cambiar su orden.

    Args:
        filas: filas con ``IdTurno`` e ``IdEquipo``.

    Returns:
        Las filas de cada par.
    """
    grupos: dict[tuple[int, int], list[dict]] = defaultdict(list)
    for fila in filas:
        grupos[fila["IdTurno"], fila["IdEquipo"]].append(fila)
    return grupos


def escribir_lecturas(
    datos: Path, destino: Path, parametros: Parametros, plan: err.PlanLecturas
) -> Counter[str]:
    """Escribe las lecturas y el control de todos los turnos.

    Args:
        datos: carpeta de los Parquet del sector.
        destino: carpeta del origen.
        parametros: los parámetros.
        plan: errores de las lecturas.

    Returns:
        Las lecturas escritas y las de cada error sembrado.
    """
    equipos = leer_filas(datos, "equipo")
    causas = {c["IdCausa"]: c["NombreCausa"] for c in leer_filas(datos, "causa")}
    estados = agrupar_por_turno_y_equipo(leer_filas(datos, "estado"))
    ciclos = agrupar_por_turno_y_equipo(leer_filas(datos, "ciclo"))
    carga_media = parametros["flota"]["carga_util_media_t"]
    cuentas: Counter[str] = Counter()
    for turno in leer_filas(datos, "turno"):
        numero = turno["IdTurno"]
        lecturas = {
            equipo["CodigoEquipo"]: armar_lecturas(
                estados[numero, equipo["IdEquipo"]],
                ciclos.get((numero, equipo["IdEquipo"]), []),
                causas,
                equipo["Tipo"] == dim.PALA,
                carga_media,
            )
            for equipo in equipos
        }
        emisor = EmisorTurno(numero, turno["FechaHoraInicio"], lecturas, plan)
        carpeta = f"{turno['Fecha']:%Y-%m-%d}_{turno['Letra']}"
        for hora in range(1, err.HORAS_POR_TURNO + 1):
            archivo = f"{carpeta}/hora_{hora:02d}.json.gz"
            cuentas["lecturas"] += escribir_lineas(
                destino / "lecturas" / archivo, emisor.emitir_hora(hora)
            )
            control = [
                json.dumps(
                    {"CodigoEquipo": equipo, "Lecturas": err.LECTURAS_POR_HORA},
                    separators=(",", ":"),
                )
                for equipo in lecturas
            ]
            escribir_lineas(destino / "control" / archivo, control)
        cuentas["lecturas"] += escribir_lineas(
            destino / "lecturas" / carpeta / "reenvio.json.gz", emisor.emitir_reenvio()
        )
        cuentas.update(emisor.sembrados)
    return cuentas


def escribir_paradas(
    datos: Path, destino: Path, paradas: Sequence[Mapping], elegidas: tuple[set, set]
) -> Counter[str]:
    """Escribe los mensajes de parada de todos los turnos.

    Args:
        datos: carpeta de los Parquet del sector.
        destino: carpeta del origen.
        paradas: las paradas numeradas.
        elegidas: paradas corregidas y paradas de apertura atrasada.

    Returns:
        Los mensajes escritos y las paradas de cada error.
    """
    corregidas, atrasadas = elegidas
    turnos = {t["IdTurno"]: t for t in leer_filas(datos, "turno")}
    codigos = {e["IdEquipo"]: e["CodigoEquipo"] for e in leer_filas(datos, "equipo")}
    inicios = {numero: t["FechaHoraInicio"] for numero, t in turnos.items()}
    cuentas: Counter[str] = Counter(
        paradas=len(paradas),
        paradas_corregidas=len(corregidas),
        aperturas_atrasadas=len(atrasadas),
    )
    mensajes = armar_mensajes(paradas, inicios, codigos, corregidas, atrasadas)
    for (numero, archivo), lineas in sorted(mensajes.items()):
        turno = turnos[numero]
        carpeta = f"{turno['Fecha']:%Y-%m-%d}_{turno['Letra']}"
        ruta = destino / "paradas" / carpeta / f"{archivo}.json.gz"
        cuentas["mensajes_parada"] += escribir_lineas(ruta, lineas)
    return cuentas


def escribir_catalogos(datos: Path, destino: Path, parametros: Parametros) -> None:
    """Copia los catálogos del sector y suma la ruta, que dice a dónde va cada pala.

    Args:
        datos: carpeta de los Parquet del sector.
        destino: carpeta del origen.
        parametros: los parámetros.
    """
    carpeta = destino / "catalogos"
    carpeta.mkdir(parents=True, exist_ok=True)
    for tabla in CATALOGOS:
        shutil.copyfile(datos / f"{tabla}.parquet", carpeta / f"{tabla}.parquet")
    palas = {e["CodigoEquipo"]: e["IdEquipo"] for e in leer_filas(datos, "equipo")}
    destinos = {d["NombreDestino"]: d["IdDestino"] for d in leer_filas(datos, "destino")}
    ruta = pa.table(
        {
            "IdPala": pa.array([palas[p["codigo"]] for p in parametros["pala"]], pa.int8()),
            "IdDestino": pa.array([destinos[p["destino"]] for p in parametros["pala"]], pa.int8()),
        }
    )
    pq.write_table(
        ruta,
        carpeta / "ruta.parquet",
        compression="zstd",
        compression_level=NIVEL_ZSTD,
        version=VERSION_PARQUET,
    )


def resumir_carpeta(carpeta: Path) -> dict[str, object]:
    """Cuenta los archivos de una carpeta y resume sus huellas en una sola.

    Args:
        carpeta: la carpeta.

    Returns:
        La cantidad de archivos y el sha256 de la lista de rutas y huellas.
    """
    rutas = sorted(
        (r for r in carpeta.rglob("*") if r.is_file()), key=lambda r: r.relative_to(carpeta).parts
    )
    huellas = "".join(
        f"{ruta.relative_to(carpeta).as_posix()} {calcular_sha256(ruta)}\n" for ruta in rutas
    )
    return {"archivos": len(rutas), "sha256": hashlib.sha256(huellas.encode()).hexdigest()}


def escribir_origen(
    datos: Path, destino: Path, parametros: Parametros, semilla: int, ruta_manifiesto: Path
) -> dict:
    """Escribe el origen completo y su manifiesto.

    Args:
        datos: carpeta de los Parquet del sector.
        destino: carpeta del origen; se borra antes de escribir.
        parametros: los parámetros.
        semilla: semilla del sector.
        ruta_manifiesto: destino del manifiesto, que se versiona.

    Returns:
        El manifiesto.
    """
    # Los errores tienen su propio flujo: sortearlos no mueve la mina.
    azar = crear_azar(semilla, "origen.errores")
    equipos = {e["CodigoEquipo"]: e["Tipo"] for e in leer_filas(datos, "equipo")}
    causas = {c["IdCausa"]: c["NombreCausa"] for c in leer_filas(datos, "causa")}
    referencia = next(t["IdTurno"] for t in leer_filas(datos, "turno") if t["EsReferencia"])
    plan = err.sortear_lecturas(equipos, referencia, azar)
    paradas = listar_paradas(leer_filas(datos, "estado"), causas)
    elegidas = err.sortear_paradas(paradas, referencia, azar)

    # El nombre de los archivos de parada depende del sorteo: no puede quedar uno anterior.
    shutil.rmtree(destino, ignore_errors=True)
    cuentas = escribir_lecturas(datos, destino, parametros, plan)
    cuentas += escribir_paradas(datos, destino, paradas, elegidas)
    escribir_catalogos(datos, destino, parametros)
    manifiesto = {
        "semilla": semilla,
        "carpetas": {
            nombre: resumir_carpeta(destino / nombre)
            for nombre in ("catalogos", "control", "lecturas", "paradas")
        },
        "cuentas": dict(sorted(cuentas.items())),
    }
    texto = json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n"
    ruta_manifiesto.write_text(texto, encoding="utf-8", newline="")
    return manifiesto
