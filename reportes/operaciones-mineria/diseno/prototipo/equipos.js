// Propósito : dibuja la página 2, desvío por equipo: cuatro cifras, la tabla de los 28 equipos vs su plan al corte, y las
//             toneladas por hora con los eventos del turno sobre el mismo eje de 12 horas.
// Entradas  : datos.json (turno, cortes, equipos, equipos_hora, horas, acciones y eventos), los colores de los
//             tokens y la fila del corte elegido.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import { dibujarHoras } from "./horas.js";
import {
  caja,
  colorPrioridad,
  conSigno,
  conSignoCifra,
  escapar,
  filas,
  formatear,
  formatearCifra,
  leyendaPrioridad,
  marcaPrioridad,
  nombrarEstado,
} from "./comun.js";

const COLUMNAS_CIFRAS = [136, 574, 1012, 1450];
const CIFRA = { y: 128, w: 422, h: 104 };
const TABLA = { x: 136, y: 248, w: 1112, h: 784 };
const Y_ENCABEZADO = 50;
const ALTO_ENCABEZADO = 30;
const ALTO_FILA = 24;
// Posición de cada columna de la tabla, relativa a su borde izquierdo.
const COL = {
  marca: 16,
  equipo: 44,
  estado: 112,
  lugar: 322,
  desde: 484,
  toneladas: { x: 532, w: 76 },
  desvio: { x: 612, w: 76 },
  barra: { x: 704, w: 164 },
  ciclo: { x: 880, w: 84 },
  linea: { x: 984, w: 112, h: 18 },
};
const LADO_MARCA_TABLA = 18;
const ALTO_BARRA = 12;
const HORAS_DEL_TURNO = 12;

/**
 * Cifra compacta de la fila superior.
 * @param {number} columna - índice de la columna, de 0 a 3.
 * @param {{etiqueta: string, cifra: string, unidad: string, lineas: Array<{texto: string, color: string}>}} cifra -
 *   textos y colores.
 * @returns {string} la cifra posicionada.
 */
function cifraCompacta(columna, cifra) {
  const lineas = cifra.lineas.map((linea) => `<p style="color:${linea.color}">${escapar(linea.texto)}</p>`).join("");
  const contenido =
    `<div><p class="etiqueta-compacta">${escapar(cifra.etiqueta)}</p>` +
    `<p class="cifra-compacta">${cifra.cifra}<span class="unidad-compacta"> ${escapar(cifra.unidad)}</span></p></div>` +
    `<div class="lineas-compacta">${lineas}</div>`;
  return caja({ x: COLUMNAS_CIFRAS[columna], y: CIFRA.y, w: CIFRA.w, h: CIFRA.h }, contenido, "panel cifra-fila");
}

/**
 * Las cuatro cifras: toneladas, disponibilidad física, uso con la eficiencia y espera en cola.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} las cuatro cifras.
 */
function cifras(datos, corte, colores) {
  const letra = datos.consultas.turno[0].Letra;
  const hayColaConAccion = filas(datos, "acciones", "IdHora", corte.IdHora).some((a) => a.CodigoRegla === "A2");
  const media =
    corte.EsperaMediaUltimaHoraMin === null
      ? "sin ciclos en la última hora"
      : `media última hora ${formatearCifra(corte.EsperaMediaUltimaHoraMin)} min`;
  const espera =
    corte.EsperaMayorMin === null
      ? { cifra: "Sin cola", unidad: "", lugar: "ningún camión al corte" }
      : { cifra: formatearCifra(corte.EsperaMayorMin), unidad: "min", lugar: corte.LugarEsperaMayor };
  return (
    cifraCompacta(0, {
      etiqueta: "Toneladas al corte",
      cifra: formatear(corte.RealCorteT, 0),
      unidad: "t",
      lineas: [
        { texto: `${conSigno(corte.DesvioT, 0)} t`, color: corte.DesvioT < 0 ? colores.principal : colores.tinta },
        { texto: `${conSignoCifra(corte.DesvioPct)} % vs plan`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(1, {
      etiqueta: "Disponibilidad física",
      cifra: formatearCifra(corte.DisponibilidadPct),
      unidad: "%",
      lineas: [
        { texto: `${formatearCifra(corte.DisponibilidadMismaLetraPct)} % en los`, color: colores.tintaSuave },
        { texto: `otros turnos ${letra}`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(2, {
      etiqueta: "Uso de la disponibilidad",
      cifra: formatearCifra(corte.UsoPct),
      unidad: "%",
      lineas: [
        { texto: `${formatearCifra(corte.UsoMismaLetraPct)} % en los otros ${letra}`, color: colores.tintaSuave },
        { texto: `eficiencia ${formatearCifra(corte.EficienciaPct)} %`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(3, {
      etiqueta: "Espera más larga en cola",
      cifra: espera.cifra,
      unidad: espera.unidad,
      lineas: [
        { texto: espera.lugar, color: hayColaConAccion ? colores.aviso : colores.tintaSuave },
        { texto: media, color: colores.tintaSuave },
      ],
    })
  );
}

/**
 * Trayecto de la línea de toneladas por hora de un equipo, hasta el corte.
 * @param {number[]} toneladas - toneladas de cada hora cerrada, en orden.
 * @param {number} tope - máximo de la escala.
 * @returns {string} el marcado SVG de la línea, o un punto si hay una sola hora.
 */
function lineaPorHora(toneladas, tope) {
  const { w, h } = COL.linea;
  const x = (indice) => (indice / (HORAS_DEL_TURNO - 1)) * (w - 4) + 2;
  const y = (valor) => h - 2 - (valor / tope) * (h - 4);
  if (toneladas.length === 1) {
    return `<circle cx="${x(0)}" cy="${y(toneladas[0])}" r="2.5" fill="currentColor"/>`;
  }
  const trayecto = toneladas.map((valor, indice) => `${indice ? "L" : "M"}${x(indice)} ${y(valor)}`).join("");
  return `<path d="${trayecto}" fill="none" stroke="currentColor" stroke-width="1.5"/>`;
}

/**
 * Una fila de la tabla de equipos.
 * @param {object} equipo - fila de equipos.
 * @param {{y: number, desvioTope: number, topes: Record<string, number>, horas: number[]}} escala - posición y
 *   escalas compartidas.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la fila posicionada.
 */
function filaEquipo(equipo, escala, colores) {
  const conAccion = equipo.Prioridad !== null;
  const colorBarra = conAccion ? colorPrioridad(equipo.Prioridad, colores) : colores.contexto;
  const medio = COL.barra.x + COL.barra.w / 2;
  const largo = equipo.DesvioT === null ? 0 : (Math.abs(equipo.DesvioT) / escala.desvioTope) * (COL.barra.w / 2 - 4);
  const barra =
    equipo.DesvioT === null
      ? `<span class="abs suave" style="left:${COL.barra.x}px;width:${COL.barra.w}px;text-align:center">sin plan</span>`
      : `<span class="abs" style="left:${equipo.DesvioT < 0 ? medio - largo : medio}px;top:6px;width:${Math.max(largo, 2)}px;height:${ALTO_BARRA}px;background:${colorBarra}"></span>`;
  const linea =
    `<svg class="abs" style="left:${COL.linea.x}px;top:3px;color:${colores.serieSecundaria}" width="${COL.linea.w}" ` +
    `height="${COL.linea.h}" aria-hidden="true">${lineaPorHora(escala.horas, escala.topes[equipo.Tipo])}</svg>`;
  const contenido =
    (conAccion
      ? `<span class="abs" style="left:${COL.marca}px;top:3px">${marcaPrioridad(equipo.Prioridad, LADO_MARCA_TABLA, colores)}</span>`
      : "") +
    `<span class="abs fuerte" style="left:${COL.equipo}px">${escapar(equipo.CodigoEquipo)}</span>` +
    `<span class="abs ${conAccion ? "" : "suave"}" style="left:${COL.estado}px">${escapar(nombrarEstado(equipo.Estado))}</span>` +
    `<span class="abs suave" style="left:${COL.lugar}px">${escapar(equipo.Lugar)}</span>` +
    `<span class="abs suave" style="left:${COL.desde}px">${equipo.HoraInicioEstado}</span>` +
    `<span class="abs num" style="left:${COL.toneladas.x}px;width:${COL.toneladas.w}px">${formatear(equipo.ToneladasCorteT, 0)}</span>` +
    `<span class="abs num" style="left:${COL.desvio.x}px;width:${COL.desvio.w}px">${equipo.DesvioT === null ? "" : conSigno(equipo.DesvioT, 0)}</span>` +
    (equipo.DesvioT === null
      ? ""
      : `<span class="abs eje-desvio" style="left:${medio}px;background:${colores.tintaSuave}"></span>`) +
    barra +
    `<span class="abs num suave" style="left:${COL.ciclo.x}px;width:${COL.ciclo.w}px">${equipo.CicloMedioMin === null ? "" : `${formatearCifra(equipo.CicloMedioMin)} min`}</span>` +
    linea;
  return caja({ x: 0, y: escala.y, w: TABLA.w, h: ALTO_FILA }, contenido, "fila-equipo");
}

/**
 * Tabla de los equipos ordenada por desvío vs su plan al corte; el que no tiene plan va al final.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function tablaEquipos(datos, corte, colores) {
  const equipos = filas(datos, "equipos", "IdHora", corte.IdHora).sort(
    (a, b) => (a.DesvioT ?? Infinity) - (b.DesvioT ?? Infinity) || a.CodigoEquipo.localeCompare(b.CodigoEquipo),
  );
  const horas = datos.consultas.equipos_hora.filter((hora) => hora.IdHora <= corte.IdHora);
  const toneladasPorEquipo = (idEquipo) =>
    horas
      .filter((hora) => hora.IdEquipo === idEquipo)
      .sort((a, b) => a.IdHora - b.IdHora)
      .map((hora) => hora.ToneladasT);
  // Las líneas comparten escala por tipo de equipo: una pala mueve varias veces lo que un camión.
  const tipoDe = Object.fromEntries(equipos.map((equipo) => [equipo.IdEquipo, equipo.Tipo]));
  const topes = {};
  for (const hora of horas) {
    const tipo = tipoDe[hora.IdEquipo];
    topes[tipo] = Math.max(topes[tipo] ?? 1, hora.ToneladasT);
  }
  const desvioTope = Math.max(...equipos.map((equipo) => Math.abs(equipo.DesvioT ?? 0)), 1);
  const encabezado =
    `<div class="abs encabezado-tabla" style="left:0;top:${Y_ENCABEZADO}px;width:${TABLA.w}px;height:${ALTO_ENCABEZADO}px">` +
    `<span class="abs" style="left:${COL.equipo}px">Equipo</span>` +
    `<span class="abs" style="left:${COL.estado}px">Estado al corte</span>` +
    `<span class="abs" style="left:${COL.lugar}px">Dónde</span>` +
    `<span class="abs" style="left:${COL.desde}px">Desde</span>` +
    `<span class="abs num" style="left:${COL.toneladas.x}px;width:${COL.toneladas.w}px">t al corte</span>` +
    `<span class="abs num" style="left:${COL.desvio.x}px;width:${COL.desvio.w}px">Desvío</span>` +
    `<span class="abs" style="left:${COL.barra.x}px;width:${COL.barra.w}px;text-align:center">vs su plan al corte</span>` +
    `<span class="abs num" style="left:${COL.ciclo.x}px;width:${COL.ciclo.w}px">Ciclo medio</span>` +
    `<span class="abs" style="left:${COL.linea.x}px">t por hora</span></div>`;
  const cuerpo = equipos
    .map((equipo, indice) =>
      filaEquipo(
        equipo,
        {
          y: Y_ENCABEZADO + ALTO_ENCABEZADO + indice * ALTO_FILA,
          desvioTope,
          topes,
          horas: toneladasPorEquipo(equipo.IdEquipo),
        },
        colores,
      ),
    )
    .join("");
  const cabeza =
    `<div class="cabeza-panel"><h2>Desvío por equipo vs plan</h2>${leyendaPrioridad(16, colores)}</div>` +
    `<p class="sub abs nota-tabla" data-prosa>Rojo y ámbar solo donde hay un aviso.</p>`;
  return caja(TABLA, cabeza + encabezado + cuerpo, "panel tabla-equipos");
}

/**
 * Titular de la página 2: cuántos camiones van bajo su plan y cuál es el más atrasado.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @returns {string} el titular.
 */
function titularEquipos(datos, corte) {
  const camiones = filas(datos, "equipos", "IdHora", corte.IdHora)
    .filter((equipo) => equipo.Tipo !== "Pala" && equipo.DesvioT !== null)
    .sort((a, b) => a.DesvioT - b.DesvioT || a.CodigoEquipo.localeCompare(b.CodigoEquipo));
  const [total, bajo] = [camiones.length, camiones.filter((camion) => camion.DesvioT < 0).length];
  if (bajo === 0) {
    return `Los ${total} camiones con plan van en su plan o sobre él`;
  }
  const falta = `${formatear(-camiones[0].DesvioT, 0)} t`;
  if (bajo === 1) {
    return `Solo 1 de ${total} camiones va bajo su plan: ${camiones[0].CodigoEquipo}, con ${falta}`;
  }
  const sujeto = bajo === total ? `Los ${bajo}` : `${bajo} de ${total}`;
  return `${sujeto} camiones van bajo su plan y el más atrasado es ${camiones[0].CodigoEquipo}, con ${falta}`;
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @param {object} corte - fila de cortes del corte elegido.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarEquipos(datos, colores, corte) {
  return {
    titular: titularEquipos(datos, corte),
    contenido:
      cifras(datos, corte, colores) + tablaEquipos(datos, corte, colores) + dibujarHoras(datos, corte, colores),
  };
}
