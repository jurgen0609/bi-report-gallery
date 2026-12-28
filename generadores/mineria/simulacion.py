"""Simula un turno ciclo por ciclo, con eventos discretos.

Entradas  : los parámetros, el turno, sus ventanas de parada y la semilla.
Salidas   : los intervalos de estado de cada equipo y los ciclos de los camiones, con los tiempos
            en décimas de minuto desde el inicio del turno.

El reloj salta de un suceso al siguiente: el fin de una fase o el borde de una ventana. Una
ventana detiene la fase, que se retoma donde quedó. Un camión detenido no se mueve, pero cede el
puesto: si cargaba o descargaba, queda primero en la cola y la pala o la chancadora atienden al
siguiente.
"""

from bisect import bisect_right
from collections.abc import Iterable
from dataclasses import dataclass, field

import numpy as np

from generadores.comun.azar import crear_azar
from generadores.mineria import dimensiones as dim
from generadores.mineria.eventos import PRECEDENCIA, Ventana
from generadores.mineria.parametros import (
    Parametros,
    a_decimas,
    sortear_duracion,
    ubicar_en_turno,
)

# Un camión que todavía no sale del estacionamiento no está en ninguna fase del ciclo.
SALIDA = "Salida"
ESTACIONAMIENTO = "Estacionamiento"
FASES_CON_RELOJ = (dim.RETORNO, dim.ACARREO, dim.DESCARGA)
# Paradas propias del camión: mientras duran, no cuenta como camión en camino ni esperando.
PARADAS_DEL_CAMION = (dim.MANTENIMIENTO, dim.FALLA, dim.SIN_OPERADOR, dim.SIN_CAUSA)
PARADAS_QUE_SACAN_LA_PALA = (dim.FALLA, dim.CAMBIO_FRENTE)
EVENTOS_PROGRAMADOS = (dim.MANTENIMIENTO, dim.CAMBIO_FRENTE)
ACUMULADOR = {
    dim.COLA_PALA: "cola_pala",
    dim.CARGA: "carga",
    dim.ACARREO: "acarreo",
    dim.COLA_DESTINO: "cola_destino",
    dim.DESCARGA: "descarga",
}


@dataclass
class Ciclo:
    """Un ciclo de camión; empieza con la cola en la pala y termina con el retorno.

    Attributes:
        camion: código del camión.
        pala: código de la pala que lo cargó.
        destino: nombre del destino.
        llegada_pala: llegada a la pala que lo cargó.
        inicio_carga: primera décima de carga.
        fin_carga: fin de la carga.
        llegada_destino: fin del acarreo.
        fin_descarga: fin de la descarga; vacío si el turno terminó antes.
        cola_pala: décimas de cola en la pala.
        carga: décimas de carga.
        acarreo: décimas de acarreo.
        cola_destino: décimas de cola en el destino.
        descarga: décimas de descarga.
        retorno: décimas de retorno, con los traslados a otra pala.
        retorno_completo: si el camión volvió a una pala.
        toneladas: carga útil; cero si no descargó.
    """

    camion: str
    pala: str = ""
    destino: str = ""
    llegada_pala: int | None = None
    inicio_carga: int | None = None
    fin_carga: int | None = None
    llegada_destino: int | None = None
    fin_descarga: int | None = None
    cola_pala: int = 0
    carga: int = 0
    acarreo: int = 0
    cola_destino: int = 0
    descarga: int = 0
    retorno: int = 0
    retorno_completo: bool = False
    toneladas: int = 0


@dataclass(eq=False)
class Pala:
    """Una pala con su cola.

    Attributes:
        codigo: como ``P-01``.
        material: material que carga.
        destino: destino de su material.
        cola: camiones esperando, en orden de llegada.
        cargando: camión en carga.
    """

    codigo: str
    material: str
    destino: str
    cola: list["Camion"] = field(default_factory=list)
    cargando: "Camion | None" = None


@dataclass(eq=False)
class Chancadora:
    """Destino con un solo punto de descarga.

    Attributes:
        cola: camiones esperando, en orden de llegada.
        descargando: camión en descarga.
    """

    cola: list["Camion"] = field(default_factory=list)
    descargando: "Camion | None" = None


@dataclass(eq=False)
class Camion:
    """Un camión y el punto del ciclo en que está.

    Attributes:
        codigo: como ``C-14``.
        material: material que lleva.
        rampa: rampa de su material.
        azar: flujo de sus duraciones y cargas.
        ciclo: ciclo en formación.
        anterior: ciclo ya descargado, que recibe el retorno.
        fase: causa de la fase en que está, o ``Salida``.
        restante: décimas que faltan del retorno, el acarreo o la descarga.
        carga_pendiente: décimas que faltan de la carga.
        pala: pala asignada.
    """

    codigo: str
    material: str
    rampa: str
    azar: np.random.Generator
    ciclo: Ciclo
    anterior: Ciclo | None = None
    fase: str = SALIDA
    restante: int = 0
    carga_pendiente: int = 0
    pala: Pala | None = None


@dataclass(frozen=True)
class Intervalo:
    """Tiempo continuo de un equipo en un estado.

    Attributes:
        equipo: código del equipo.
        inicio: primera décima.
        fin: primera décima fuera del intervalo.
        causa: causa de tiempo.
        lugar: frente, rampa, destino o estacionamiento.
        fin_previsto: fin anunciado del mantenimiento o cambio de frente en curso.
    """

    equipo: str
    inicio: int
    fin: int
    causa: str
    lugar: str
    fin_previsto: int | None


@dataclass(frozen=True)
class ResultadoTurno:
    """Lo que pasó en un turno.

    Attributes:
        intervalos: estados de todos los equipos.
        ciclos: ciclos que terminaron su carga.
    """

    intervalos: list[Intervalo]
    ciclos: list[Ciclo]


class SimulacionTurno:
    """Reloj, equipos y colas de un turno."""

    def __init__(
        self,
        parametros: Parametros,
        turno: dim.Turno,
        ventanas: dict[str, list[Ventana]],
        semilla: int,
    ) -> None:
        """Deja la flota vacía en el estacionamiento.

        Args:
            parametros: los parámetros.
            turno: el turno.
            ventanas: ventanas de parada de cada equipo.
            semilla: semilla del sector.
        """
        self.tiempos = parametros["ciclo"]
        self.flota = parametros["flota"]
        self.fin = a_decimas(parametros["sector"]["minutos_turno"])
        self.ventanas = ventanas
        self.bordes = sorted(
            {b for lista in ventanas.values() for v in lista for b in (v.inicio, v.fin)}
        )
        self.palas = [Pala(p["codigo"], p["material"], p["destino"]) for p in parametros["pala"]]
        self.rampas = {d["nombre"]: d["rampa"] for d in parametros["destino"]}
        self.con_cola = {d["nombre"] for d in parametros["destino"] if d["una_descarga_a_la_vez"]}
        self.chancadora = Chancadora()
        self.camiones = self._crear_camiones(parametros, turno, semilla)
        self.azar_asignacion = crear_azar(semilla, f"asignacion.turno{turno.id:02d}")
        self.lento = self._leer_acarreo_lento(parametros, turno)
        self.t = 0
        self.paradas: dict[str, str | None] = {}
        self.abiertos: dict[str, tuple[int, tuple[str, str, int | None]]] = {}
        self.intervalos: list[Intervalo] = []
        self.ciclos: list[Ciclo] = []

    def _crear_camiones(
        self, parametros: Parametros, turno: dim.Turno, semilla: int
    ) -> list[Camion]:
        rampa_material = {pala.material: self.rampas[pala.destino] for pala in self.palas}
        camiones = []
        for equipo in dim.listar_equipos(parametros):
            if equipo.tipo != dim.CAMION:
                continue
            azar = crear_azar(semilla, f"ciclo.turno{turno.id:02d}.{equipo.codigo}")
            camiones.append(
                Camion(
                    equipo.codigo,
                    equipo.material,
                    rampa_material[equipo.material],
                    azar,
                    Ciclo(equipo.codigo),
                )
            )
        return camiones

    def _leer_acarreo_lento(
        self, parametros: Parametros, turno: dim.Turno
    ) -> tuple[str, int, int] | None:
        if not turno.es_referencia:
            return None
        guion = parametros["guion"]
        inicio = parametros["sector"][f"inicio_turno_{turno.letra.lower()}"]
        return (
            guion["acarreo_lento_camion"],
            ubicar_en_turno(guion["acarreo_lento_desde"], inicio),
            a_decimas(guion["acarreo_lento"]),
        )

    def simular(self) -> ResultadoTurno:
        """Corre el turno completo.

        Returns:
            Los intervalos y los ciclos.
        """
        self._evaluar_paradas()
        while self.t < self.fin:
            self._liberar_puestos()
            self._despachar_salidas()
            self._redirigir()
            self._atender()
            self._registrar()
            siguiente = self._buscar_siguiente()
            self._avanzar(siguiente - self.t)
            self.t = siguiente
            # Lo que termina justo al fin del turno no cuenta: el turno ya cerró.
            if self.t < self.fin:
                self._evaluar_paradas()
                self._completar_fases()
        self._cerrar_intervalos(self.abiertos)
        return ResultadoTurno(self.intervalos, self.ciclos)

    # Paradas

    def _activas(self, codigo: str) -> list[str]:
        return [v.causa for v in self.ventanas[codigo] if v.inicio <= self.t < v.fin]

    def _evaluar_paradas(self) -> None:
        self.paradas = {
            codigo: min(self._activas(codigo), key=PRECEDENCIA.__getitem__, default=None)
            for codigo in self.ventanas
        }

    def _esta_fuera(self, pala: Pala) -> bool:
        return any(causa in PARADAS_QUE_SACAN_LA_PALA for causa in self._activas(pala.codigo))

    # Colas y asignación

    def _liberar_puestos(self) -> None:
        # El camión vuelve a la cabeza de la cola si se detiene él o la pala que lo carga.
        for pala in self.palas:
            camion = pala.cargando
            if camion and (self.paradas[pala.codigo] or self.paradas[camion.codigo]):
                camion.fase = dim.COLA_PALA
                pala.cola.insert(0, camion)
                pala.cargando = None
        camion = self.chancadora.descargando
        if camion and self.paradas[camion.codigo]:
            camion.fase = dim.COLA_DESTINO
            self.chancadora.cola.insert(0, camion)
            self.chancadora.descargando = None

    def _asignar(self, camion: Camion) -> Pala:
        del_material = [p for p in self.palas if p.material == camion.material]
        candidatas = [p for p in del_material if not self._esta_fuera(p)] or del_material
        cargas = [
            sum(
                otro.pala is pala
                and otro is not camion
                and otro.fase in (dim.RETORNO, dim.COLA_PALA)
                and self.paradas[otro.codigo] not in PARADAS_DEL_CAMION
                for otro in self.camiones
            )
            for pala in candidatas
        ]
        empates = [p for p, carga in zip(candidatas, cargas, strict=True) if carga == min(cargas)]
        return empates[int(self.azar_asignacion.integers(len(empates)))]

    def _despachar_salidas(self) -> None:
        for camion in self.camiones:
            if camion.fase == SALIDA and not self.paradas[camion.codigo]:
                camion.pala = self._asignar(camion)
                camion.fase = dim.RETORNO
                camion.restante = sortear_duracion(camion.azar, self.tiempos["viaje_inicio"])

    def _redirigir(self) -> None:
        traslado = a_decimas(self.tiempos["traslado"])
        for camion in self.camiones:
            en_camino = camion.fase in (dim.RETORNO, dim.COLA_PALA)
            if not en_camino or self.paradas[camion.codigo] or not self._esta_fuera(camion.pala):
                continue
            otras = [
                p for p in self.palas if p.material == camion.material and not self._esta_fuera(p)
            ]
            if not otras:
                continue
            if camion.fase == dim.COLA_PALA:
                camion.pala.cola.remove(camion)
                camion.fase = dim.RETORNO
                camion.restante = traslado
                if camion.anterior:
                    camion.anterior.retorno_completo = False
            else:
                camion.restante += traslado
            camion.pala = otras[0]

    def _primero_listo(self, cola: list[Camion]) -> Camion | None:
        return next((c for c in cola if not self.paradas[c.codigo]), None)

    def _atender(self) -> None:
        for pala in self.palas:
            libre = not pala.cargando and not self.paradas[pala.codigo]
            if libre and (camion := self._primero_listo(pala.cola)):
                self._iniciar_carga(pala, camion)
        if not self.chancadora.descargando and (
            camion := self._primero_listo(self.chancadora.cola)
        ):
            self.chancadora.cola.remove(camion)
            self.chancadora.descargando = camion
            camion.fase = dim.DESCARGA
            camion.restante = camion.restante or sortear_duracion(
                camion.azar, self.tiempos["descarga"]
            )

    def _iniciar_carga(self, pala: Pala, camion: Camion) -> None:
        pala.cola.remove(camion)
        pala.cargando = camion
        camion.fase = dim.CARGA
        camion.carga_pendiente = camion.carga_pendiente or sortear_duracion(
            camion.azar, self.tiempos["carga"]
        )
        if camion.ciclo.inicio_carga is None:
            camion.ciclo.inicio_carga = self.t

    # Reloj

    def _faltante(self, camion: Camion) -> int | None:
        if camion.fase == dim.CARGA:
            return camion.carga_pendiente
        return camion.restante if camion.fase in FASES_CON_RELOJ else None

    def _buscar_siguiente(self) -> int:
        posicion = bisect_right(self.bordes, self.t)
        candidatos = [self.fin, *self.bordes[posicion : posicion + 1]]
        for camion in self.camiones:
            faltante = self._faltante(camion)
            if faltante is not None and not self.paradas[camion.codigo]:
                candidatos.append(self.t + faltante)
        return min(candidatos)

    def _avanzar(self, lapso: int) -> None:
        for camion in self.camiones:
            if self.paradas[camion.codigo]:
                continue
            if camion.fase == dim.RETORNO:
                if camion.anterior:
                    camion.anterior.retorno += lapso
            elif campo := ACUMULADOR.get(camion.fase):
                setattr(camion.ciclo, campo, getattr(camion.ciclo, campo) + lapso)
            if camion.fase == dim.CARGA:
                camion.carga_pendiente -= lapso
            elif camion.fase in FASES_CON_RELOJ:
                camion.restante -= lapso

    def _completar_fases(self) -> None:
        transiciones = {
            dim.RETORNO: self._llegar_a_pala,
            dim.CARGA: self._salir_cargado,
            dim.ACARREO: self._llegar_a_destino,
            dim.DESCARGA: self._descargar,
        }
        for camion in self.camiones:
            if self._faltante(camion) == 0:
                transiciones[camion.fase](camion)

    # Transiciones del ciclo

    def _llegar_a_pala(self, camion: Camion) -> None:
        camion.fase = dim.COLA_PALA
        camion.pala.cola.append(camion)
        camion.ciclo.llegada_pala = self.t
        if camion.anterior:
            camion.anterior.retorno_completo = True

    def _salir_cargado(self, camion: Camion) -> None:
        pala = camion.pala
        pala.cargando = None
        ciclo = camion.ciclo
        ciclo.fin_carga = self.t
        ciclo.pala = pala.codigo
        ciclo.destino = pala.destino
        self.ciclos.append(ciclo)
        camion.fase = dim.ACARREO
        camion.restante = sortear_duracion(camion.azar, self.tiempos["acarreo"])
        if self.lento and camion.codigo == self.lento[0] and self.t >= self.lento[1]:
            camion.restante = self.lento[2]

    def _llegar_a_destino(self, camion: Camion) -> None:
        camion.ciclo.llegada_destino = self.t
        if camion.ciclo.destino in self.con_cola:
            camion.fase = dim.COLA_DESTINO
            self.chancadora.cola.append(camion)
        else:
            camion.fase = dim.DESCARGA
            camion.restante = sortear_duracion(camion.azar, self.tiempos["descarga"])

    def _descargar(self, camion: Camion) -> None:
        if self.chancadora.descargando is camion:
            self.chancadora.descargando = None
        minimo, maximo = self.flota["carga_util_t"]
        carga = camion.azar.normal(
            self.flota["carga_util_media_t"], self.flota["carga_util_desviacion_t"]
        )
        camion.ciclo.fin_descarga = self.t
        camion.ciclo.toneladas = int(min(max(round(carga), minimo), maximo))
        camion.anterior, camion.ciclo = camion.ciclo, Ciclo(camion.codigo)
        camion.pala = self._asignar(camion)
        camion.fase = dim.RETORNO
        camion.restante = sortear_duracion(camion.azar, self.tiempos["retorno"])

    # Estados

    def _fin_previsto(self, codigo: str) -> int | None:
        return next(
            (
                v.fin
                for v in self.ventanas[codigo]
                if v.causa in EVENTOS_PROGRAMADOS and v.inicio <= self.t < v.fin
            ),
            None,
        )

    def _lugar(self, camion: Camion) -> str:
        if camion.fase == SALIDA:
            return ESTACIONAMIENTO
        if camion.fase in (dim.RETORNO, dim.ACARREO):
            return camion.rampa
        if camion.fase in (dim.COLA_PALA, dim.CARGA):
            return f"Frente {camion.pala.codigo}"
        return camion.ciclo.destino

    def _leer_estados(self) -> Iterable[tuple[str, tuple[str, str, int | None]]]:
        for pala in self.palas:
            ocupacion = dim.CARGA if pala.cargando else dim.ESPERA_CAMION
            causa = self.paradas[pala.codigo] or ocupacion
            yield pala.codigo, (causa, f"Frente {pala.codigo}", self._fin_previsto(pala.codigo))
        for camion in self.camiones:
            causa = self.paradas[camion.codigo] or camion.fase
            previsto = self._fin_previsto(camion.codigo)
            yield camion.codigo, (causa, self._lugar(camion), previsto)

    def _registrar(self) -> None:
        cambiados = {}
        for codigo, estado in self._leer_estados():
            abierto = self.abiertos.get(codigo)
            if abierto and abierto[1] == estado:
                continue
            if abierto:
                cambiados[codigo] = abierto
            self.abiertos[codigo] = (self.t, estado)
        self._cerrar_intervalos(cambiados)

    def _cerrar_intervalos(self, abiertos: dict[str, tuple[int, tuple]]) -> None:
        for codigo, (inicio, (causa, lugar, previsto)) in abiertos.items():
            self.intervalos.append(Intervalo(codigo, inicio, self.t, causa, lugar, previsto))
