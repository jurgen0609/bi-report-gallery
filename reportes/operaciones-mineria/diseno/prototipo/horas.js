// Propósito : dibuja las toneladas por hora y los eventos del turno sobre un mismo eje de 12 horas, para ver qué evento
//             coincide con cada hora bajo el plan.
// Entradas  : datos.json (horas y eventos), la fila del corte y los colores de los tokens.
// Salidas   : el panel, en coordenadas del lienzo de 1920x1080.

import { caja, conSigno, escapar, formatear, minutosAlCorte } from "./comun.js";

const PANEL = { x: 1264, y: 248, w: 608, h: 784 };
const EJE = { x: 152, w: 432, horas: 12, minutos: 720 };
const TONELADAS = { y: 124, h: 252, paso: 5000 };
const Y_HORAS = TONELADAS.y + TONELADAS.h + 22;
// Las filas de eventos se reparten el alto que queda; con las 8 causas del modelo entran a 42 px.
const EVENTOS = { y: 424, h: 340, altoMaximo: 58, barra: 10, rotulo: 13 };
const RADIO = 6;
const LETRA_BRECHA = 13;
// Un evento con más equipos que estos detiene a la mina y se marca con una franja sobre las dos partes.
const EQUIPOS_PARA_NOMBRAR = 3;
const ANCHO_LETRA = 7;
const CAUSAS_CORTAS = { "Mantenimiento programado": "Mantenimiento" };

/**
 * Posición de un minuto del turno en el eje compartido.
 * @param {number} minuto - minutos desde el inicio del turno.
 * @returns {number} la coordenada en el panel.
 */
function xMinuto(minuto) {
  return EJE.x + (minuto / EJE.minutos) * EJE.w;
}

/**
 * Los eventos que ya empezaron al corte, sin mostrar un fin que todavía no se sabe.
 * @param {object} datos - datos.json.
 * @param {number} minutoCorte - minutos del turno al corte.
 * @returns {object[]} los eventos con «hasta», «enCurso» y «previsto».
 */
function eventosAlCorte(datos, minutoCorte) {
  return datos.consultas.eventos
    .filter((evento) => evento.MinutoInicio < minutoCorte)
    .sort((a, b) => a.MinutoInicio - b.MinutoInicio || a.Causa.localeCompare(b.Causa))
    .map((evento) => {
      const enCurso = evento.MinutoFin > minutoCorte;
      return {
        ...evento,
        enCurso,
        hasta: enCurso ? minutoCorte : evento.MinutoFin,
        previsto: enCurso && evento.HoraFinPrevisto !== null ? evento.MinutoFin : null,
        quien: evento.Equipos > EQUIPOS_PARA_NOMBRAR ? `${evento.Equipos} equipos` : evento.CodigosEquipo,
      };
    });
}

/**
 * Lo que dice el subtítulo: con cuántas horas bajo el plan coincide el evento que detuvo a más equipos.
 * @param {object[]} eventos - los eventos al corte.
 * @param {object[]} cerradas - las horas cerradas.
 * @returns {string} la frase.
 */
function leerCoincidencia(eventos, cerradas) {
  const general = eventos.find((evento) => evento.Equipos > EQUIPOS_PARA_NOMBRAR);
  if (!general) {
    return "Cada trazo va del plan de la hora a lo que se movió.";
  }
  const bajas = cerradas.filter(
    (hora) =>
      hora.RealT < hora.PlanT && general.MinutoInicio < hora.IdHora * 60 && general.hasta > (hora.IdHora - 1) * 60,
  ).length;
  const cuantas = { 0: "ninguna hora", 1: "1 hora" }[bajas] ?? `${bajas} horas`;
  return `${general.Causa} de las ${general.HoraInicio}: coincide con ${cuantas} bajo el plan.`;
}

/**
 * Un trazo por hora cerrada, del plan al real, con la brecha escrita solo si quedó bajo el plan.
 * @param {object[]} cerradas - las horas cerradas.
 * @param {(toneladas: number) => number} y - la escala vertical.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
function trazosPorHora(cerradas, y, colores) {
  let yAnterior = -Infinity;
  return cerradas
    .map((hora) => {
      const x = xMinuto((hora.IdHora - 0.5) * 60);
      const esBaja = hora.RealT < hora.PlanT;
      const color = esBaja ? colores.principal : colores.tintaSuave;
      const yPropio = y(hora.RealT) + RADIO + LETRA_BRECHA + 2;
      // Dos rótulos de horas seguidas no entran a la misma altura: el segundo baja una línea.
      const seTocan = esBaja && Math.abs(yPropio - yAnterior) < LETRA_BRECHA + 1;
      const yRotulo = seTocan ? yAnterior + LETRA_BRECHA + 2 : yPropio;
      yAnterior = esBaja ? yRotulo : -Infinity;
      const rotulo = esBaja
        ? `<text x="${x}" y="${yRotulo}" text-anchor="middle" ` +
          `font-size="${LETRA_BRECHA}" font-weight="600" fill="${colores.tinta}">${conSigno(hora.RealT - hora.PlanT, 0)}</text>`
        : "";
      return (
        `<g class="hora-real"><title>${hora.HoraInicio} a ${hora.HoraFin}: ${formatear(hora.RealT, 0)} t vs ` +
        `${formatear(hora.PlanT, 0)} t de plan</title><line x1="${x}" x2="${x}" y1="${y(hora.PlanT)}" y2="${y(hora.RealT)}" ` +
        `stroke="${color}" stroke-width="4"/><circle cx="${x}" cy="${y(hora.RealT)}" r="${RADIO}" fill="${color}"/>${rotulo}</g>`
      );
    })
    .join("");
}

/**
 * Los ejes, el plan de las 12 horas en línea punteada y las horas al pie.
 * @param {object[]} horas - las 12 horas.
 * @param {number} tope - máximo de la escala.
 * @param {(toneladas: number) => number} y - la escala vertical.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
function fondoDeHoras(horas, tope, y, colores) {
  const niveles = Array.from({ length: tope / TONELADAS.paso + 1 }, (_, indice) => indice * TONELADAS.paso);
  const ejes = niveles.map(
    (nivel) =>
      `<line x1="${EJE.x}" x2="${EJE.x + EJE.w}" y1="${y(nivel)}" y2="${y(nivel)}" stroke="${colores.borde}"/>` +
      `<text x="${EJE.x - 12}" y="${y(nivel) + 5}" text-anchor="end" font-size="14" fill="${colores.tintaSuave}">${formatear(nivel, 0)}</text>`,
  );
  const plan = horas
    .map(
      (hora) =>
        `${hora.IdHora === 1 ? "M" : "V"}${hora.IdHora === 1 ? `${EJE.x} ` : ""}${y(hora.PlanT)}H${xMinuto(hora.IdHora * 60)}`,
    )
    .join("");
  const marcas = horas
    .filter((hora) => hora.IdHora % 2 === 1)
    .map(
      (hora) =>
        `<text x="${xMinuto((hora.IdHora - 1) * 60)}" y="${Y_HORAS}" text-anchor="middle" font-size="14" ` +
        `fill="${colores.tintaSuave}">${hora.HoraInicio}</text>`,
    );
  return (
    ejes.join("") +
    `<path d="${plan}" fill="none" stroke="${colores.tinta}" stroke-width="2" stroke-dasharray="5 4"/>` +
    marcas.join("")
  );
}

/**
 * Dónde se escribe el rótulo de un evento para que ni el borde del panel ni la línea del corte lo crucen.
 * @param {string} texto - el rótulo.
 * @param {number} desde - donde empieza la barra.
 * @param {number} xCorte - la línea del corte.
 * @returns {{x: number, ancla: string}} la coordenada y el punto de anclaje.
 */
function ubicarRotulo(texto, desde, xCorte) {
  const ancho = texto.length * ANCHO_LETRA;
  if (desde + ancho < xCorte) {
    return { x: desde, ancla: "start" };
  }
  return xCorte - ancho > EJE.x ? { x: xCorte - 6, ancla: "end" } : { x: xCorte + 6, ancla: "start" };
}

/**
 * Las barras de una causa y el rótulo del evento, si es el único de su fila o si sigue en curso.
 * @param {object} evento - un evento al corte.
 * @param {{y: number, esUnico: boolean, xCorte: number}} fila - su fila en la línea de tiempo.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
function barraEvento(evento, { y, esUnico, xCorte }, colores) {
  const [desde, hasta] = [xMinuto(evento.MinutoInicio), xMinuto(evento.hasta)];
  const color = evento.Equipos > EQUIPOS_PARA_NOMBRAR ? colores.principal : colores.tintaSuave;
  const barra = (x, ancho, relleno) =>
    `<rect x="${x}" y="${y + EVENTOS.rotulo + 6}" width="${Math.max(ancho, 3)}" height="${EVENTOS.barra}" fill="${relleno}"/>`;
  const previsto = evento.previsto === null ? "" : barra(hasta, xMinuto(evento.previsto) - hasta, colores.contexto);
  const texto = evento.enCurso ? `${evento.quien}, en curso` : evento.quien;
  const lugar = ubicarRotulo(texto, desde, xCorte);
  const rotulo =
    esUnico || evento.enCurso
      ? `<text x="${lugar.x}" y="${y + EVENTOS.rotulo}" text-anchor="${lugar.ancla}" ` +
        `font-size="14" fill="${colores.tinta}">${escapar(texto)}</text>`
      : "";
  const minutos = evento.hasta - evento.MinutoInicio;
  return (
    `<g class="evento"><title>${escapar(evento.Causa)}, ${escapar(evento.quien)}: desde las ${evento.HoraInicio}, ` +
    `${minutos} min${evento.enCurso ? " y sigue" : ""}</title>${barra(desde, hasta - desde, color)}${previsto}${rotulo}</g>`
  );
}

/**
 * La línea de tiempo: una fila por causa, en el orden en que empezaron.
 * @param {object[]} eventos - los eventos al corte.
 * @param {{alto: number, xCorte: number}} medidas - el alto de cada fila y la línea del corte.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
function lineaDeTiempo(eventos, { alto, xCorte }, colores) {
  const causas = [...new Set(eventos.map((evento) => evento.Causa))];
  return causas
    .map((causa, indice) => {
      const y = EVENTOS.y + indice * alto;
      const propios = eventos.filter((evento) => evento.Causa === causa);
      return (
        `<text x="20" y="${y + EVENTOS.rotulo + 15}" font-size="14" fill="${colores.tintaSuave}">` +
        `${escapar(CAUSAS_CORTAS[causa] ?? causa)}</text>` +
        propios.map((evento) => barraEvento(evento, { y, esUnico: propios.length === 1, xCorte }, colores)).join("")
      );
    })
    .join("");
}

/**
 * Dibuja el panel de toneladas por hora y eventos.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el panel posicionado.
 */
export function dibujarHoras(datos, corte, colores) {
  const horas = datos.consultas.horas;
  const cerradas = horas.filter((hora) => hora.IdHora <= corte.IdHora);
  const eventos = eventosAlCorte(datos, minutosAlCorte(corte));
  const maximo = Math.max(...horas.map((hora) => hora.PlanT), ...cerradas.map((hora) => hora.RealT));
  const tope = Math.ceil(maximo / TONELADAS.paso) * TONELADAS.paso;
  const y = (toneladas) => TONELADAS.y + TONELADAS.h - (toneladas / tope) * TONELADAS.h;
  const causas = new Set(eventos.map((evento) => evento.Causa)).size;
  const alto = Math.min(EVENTOS.altoMaximo, EVENTOS.h / Math.max(causas, 1));
  const pie = EVENTOS.y + causas * alto;
  const franjas = eventos
    .filter((evento) => evento.Equipos > EQUIPOS_PARA_NOMBRAR)
    .map((evento) => {
      const desde = xMinuto(evento.MinutoInicio);
      return (
        `<rect x="${desde}" y="${TONELADAS.y}" width="${xMinuto(evento.hasta) - desde}" height="${pie - TONELADAS.y}" ` +
        `fill="${colores.accionSuave}"/>`
      );
    })
    .join("");
  const xCorte = xMinuto(minutosAlCorte(corte));
  const lineaCorte =
    `<line x1="${xCorte}" x2="${xCorte}" y1="${TONELADAS.y - 8}" y2="${pie}" stroke="${colores.tintaSuave}"/>` +
    `<text x="${xCorte}" y="${TONELADAS.y - 14}" text-anchor="${corte.HorasRestantes === 0 ? "end" : "middle"}" ` +
    `font-size="14" font-weight="600" fill="${colores.tinta}">${corte.HoraCorte}</text>`;
  return caja(
    PANEL,
    `<svg class="abs" style="left:0;top:0" width="${PANEL.w}" height="${PANEL.h}" role="img" ` +
      `aria-label="Toneladas de cada hora vs su plan y eventos del turno">${franjas}${fondoDeHoras(horas, tope, y, colores)}` +
      `${lineaCorte}${trazosPorHora(cerradas, y, colores)}${lineaDeTiempo(eventos, { alto, xCorte }, colores)}</svg>` +
      `<h2>Toneladas por hora y eventos</h2><p class="sub sub-horas" data-prosa>${escapar(leerCoincidencia(eventos, cerradas))}</p>`,
    "panel bloque-horas",
  );
}
