// Propósito : dibuja la página 2, equipos por desvío (dirección O3, lista de acción primero): cuatro cifras, la tabla
//             de los 28 equipos contra su plan al corte, las toneladas por hora y los eventos del turno.
// Entradas  : datos.json (turno, cortes, equipos, equipos_hora, horas, acciones y eventos), los colores de los
//             tokens y la fila del corte elegido.
// Salidas   : el titular de hallazgo y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  colorPrioridad,
  conSigno,
  escapar,
  filas,
  formatear,
  leyendaPrioridad,
  marcaPrioridad,
  minutosAlCorte,
} from "./comun.js";

// Columnas de 4 de zonas.json para las cifras; la tabla ocupa dos tercios y los paneles, el tercio derecho.
const COLUMNAS_CIFRAS = [48, 510, 972, 1434];
const CIFRA = { y: 156, w: 438, h: 96 };
const TABLA = { x: 48, y: 276, w: 1208, h: 756 };
const ALTO_ENCABEZADO = 32;
const ALTO_FILA = 24;
const PANEL_HORAS = { x: 1280, y: 276, w: 592, h: 340 };
const PANEL_EVENTOS = { x: 1280, y: 640, w: 592, h: 392 };
// Posición de cada columna de la tabla, relativa a su borde izquierdo.
const COL = {
  marca: 8,
  regla: 32,
  equipo: 70,
  estado: 138,
  lugar: 356,
  desde: 524,
  toneladas: { x: 584, w: 76 },
  desvio: { x: 668, w: 76 },
  barra: { x: 760, w: 180 },
  ciclo: { x: 956, w: 84 },
  linea: { x: 1064, w: 132, h: 18 },
};
const LADO_MARCA_TABLA = 18;
const ALTO_BARRA = 12;
const GRAFICO_HORAS = { x: 56, y: 76, w: 496, h: 214 };
const ANCHO_BARRA_HORA = 24;
const ANCHO_PLAN_HORA = 34;
const PASO_EJE_HORAS = 5000;
const HORAS_DEL_TURNO = 12;
const EQUIPOS_PARA_NOMBRAR = 3;

/**
 * Cifra compacta de la fila superior.
 * @param {number} columna - índice de la columna, de 0 a 3.
 * @param {{etiqueta: string, cifra: string, unidad: string, lineas: Array<{texto: string, color: string}>}} cifra
 *   - textos y colores.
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
      : `media última hora ${formatear(corte.EsperaMediaUltimaHoraMin, 1)} min`;
  const espera =
    corte.EsperaMayorMin === null
      ? { cifra: "Sin cola", unidad: "", lugar: "ningún camión en cola al corte" }
      : { cifra: formatear(corte.EsperaMayorMin, 1), unidad: "min", lugar: corte.LugarEsperaMayor };
  return (
    cifraCompacta(0, {
      etiqueta: "Toneladas al corte",
      cifra: formatear(corte.RealCorteT, 0),
      unidad: "t",
      lineas: [
        { texto: `${conSigno(corte.DesvioT, 0)} t`, color: corte.DesvioT < 0 ? colores.aviso : colores.bien },
        { texto: `${conSigno(corte.DesvioPct, 1)} % del plan al corte`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(1, {
      etiqueta: "Disponibilidad física, camiones",
      cifra: formatear(corte.DisponibilidadPct, 1),
      unidad: "%",
      lineas: [
        { texto: `${formatear(corte.DisponibilidadMismaLetraPct, 1)} % en los`, color: colores.tintaSuave },
        { texto: `otros turnos ${letra} al corte`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(2, {
      etiqueta: "Uso de la disponibilidad",
      cifra: formatear(corte.UsoPct, 1),
      unidad: "%",
      lineas: [
        { texto: `${formatear(corte.UsoMismaLetraPct, 1)} % en los otros ${letra}`, color: colores.tintaSuave },
        { texto: `eficiencia ${formatear(corte.EficienciaPct, 1)} %`, color: colores.tintaSuave },
      ],
    }) +
    cifraCompacta(3, {
      etiqueta: "Espera en cola, la más larga",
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
  const colorBarra = conAccion ? colorPrioridad(equipo.Prioridad, colores) : colores.principal;
  const medio = COL.barra.x + COL.barra.w / 2;
  const largo = equipo.DesvioT === null ? 0 : (Math.abs(equipo.DesvioT) / escala.desvioTope) * (COL.barra.w / 2 - 4);
  const barra =
    equipo.DesvioT === null
      ? `<span class="abs suave" style="left:${COL.barra.x}px;width:${COL.barra.w}px;text-align:center">sin plan, en taller</span>`
      : `<span class="abs" style="left:${equipo.DesvioT < 0 ? medio - largo : medio}px;top:6px;width:${Math.max(largo, 2)}px;height:${ALTO_BARRA}px;background:${colorBarra}"></span>`;
  const linea =
    `<svg class="abs" style="left:${COL.linea.x}px;top:3px;color:${colores.serieSecundaria}" width="${COL.linea.w}" ` +
    `height="${COL.linea.h}" aria-hidden="true">${lineaPorHora(escala.horas, escala.topes[equipo.Tipo])}</svg>`;
  const contenido =
    (conAccion
      ? `<span class="abs" style="left:${COL.marca}px;top:3px">${marcaPrioridad(equipo.Prioridad, LADO_MARCA_TABLA, colores)}</span>` +
        `<span class="abs fuerte" style="left:${COL.regla}px;color:${colorBarra}">${escapar(equipo.Reglas)}</span>`
      : "") +
    `<span class="abs fuerte" style="left:${COL.equipo}px">${escapar(equipo.CodigoEquipo)}</span>` +
    `<span class="abs ${conAccion ? "" : "suave"}" style="left:${COL.estado}px">${escapar(equipo.Estado)}</span>` +
    `<span class="abs suave" style="left:${COL.lugar}px">${escapar(equipo.Lugar)}</span>` +
    `<span class="abs suave" style="left:${COL.desde}px">${equipo.HoraInicioEstado}</span>` +
    `<span class="abs num" style="left:${COL.toneladas.x}px;width:${COL.toneladas.w}px">${formatear(equipo.ToneladasCorteT, 0)}</span>` +
    `<span class="abs num" style="left:${COL.desvio.x}px;width:${COL.desvio.w}px">${equipo.DesvioT === null ? "" : conSigno(equipo.DesvioT, 0)}</span>` +
    (equipo.DesvioT === null
      ? ""
      : `<span class="abs eje-desvio" style="left:${medio}px;background:${colores.tintaSuave}"></span>`) +
    barra +
    `<span class="abs num suave" style="left:${COL.ciclo.x}px;width:${COL.ciclo.w}px">${equipo.CicloMedioMin === null ? "" : `${formatear(equipo.CicloMedioMin, 1)} min`}</span>` +
    linea;
  return caja({ x: 0, y: escala.y, w: TABLA.w, h: ALTO_FILA }, contenido, "fila-equipo");
}

/**
 * Tabla de los equipos ordenada por desvío contra su plan al corte; el que no tiene plan va al final.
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
    `<div class="abs encabezado-tabla" style="left:0;top:0;width:${TABLA.w}px;height:${ALTO_ENCABEZADO}px">` +
    `<span class="abs" style="left:${COL.equipo}px">Equipo</span>` +
    `<span class="abs" style="left:${COL.estado}px">Estado al corte</span>` +
    `<span class="abs" style="left:${COL.lugar}px">Dónde</span>` +
    `<span class="abs" style="left:${COL.desde}px">Desde</span>` +
    `<span class="abs num" style="left:${COL.toneladas.x}px;width:${COL.toneladas.w}px">t al corte</span>` +
    `<span class="abs num" style="left:${COL.desvio.x}px;width:${COL.desvio.w}px">Desvío</span>` +
    `<span class="abs" style="left:${COL.barra.x}px;width:${COL.barra.w}px;text-align:center">contra su plan al corte</span>` +
    `<span class="abs num" style="left:${COL.ciclo.x}px;width:${COL.ciclo.w}px">Ciclo medio</span>` +
    `<span class="abs" style="left:${COL.linea.x}px">t por hora, 07:00 a 19:00</span></div>`;
  const cuerpo = equipos
    .map((equipo, indice) =>
      filaEquipo(
        equipo,
        { y: ALTO_ENCABEZADO + indice * ALTO_FILA, desvioTope, topes, horas: toneladasPorEquipo(equipo.IdEquipo) },
        colores,
      ),
    )
    .join("");
  const yNota = ALTO_ENCABEZADO + equipos.length * ALTO_FILA + 14;
  const nota =
    `<div class="abs nota-tabla" style="left:0;top:${yNota}px;width:${TABLA.w}px">` +
    `<p>Desvío en toneladas contra el plan al corte de cada equipo. Rojo y ámbar solo en las filas con acción; ` +
    `ciclo medio de las vueltas completas antes del corte.</p>${leyendaPrioridad(16, colores)}</div>`;
  return caja(TABLA, encabezado + cuerpo + nota, "tabla-equipos");
}

/**
 * Panel de toneladas por hora: el real de las horas cerradas y el plan de las 12 horas del turno.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el panel posicionado.
 */
function panelHoras(datos, corte, colores) {
  const horas = datos.consultas.horas;
  const cerradas = horas.filter((hora) => hora.IdHora <= corte.IdHora);
  const maximo = Math.max(...horas.map((hora) => hora.PlanT), ...cerradas.map((hora) => hora.RealT));
  const tope = Math.ceil(maximo / PASO_EJE_HORAS) * PASO_EJE_HORAS;
  const { x: x0, y: y0, w, h } = GRAFICO_HORAS;
  const paso = w / HORAS_DEL_TURNO;
  const y = (toneladas) => y0 + h - (toneladas / tope) * h;
  const centro = (hora) => x0 + (hora.IdHora - 0.5) * paso;
  const ejes = [];
  for (let valor = 0; valor <= tope; valor += PASO_EJE_HORAS) {
    ejes.push(
      `<line x1="${x0}" x2="${x0 + w}" y1="${y(valor)}" y2="${y(valor)}" stroke="${colores.borde}" stroke-width="1"/>` +
        `<text x="${x0 - 8}" y="${y(valor) + 4}" text-anchor="end" font-size="12" fill="${colores.tintaSuave}">${formatear(valor, 0)}</text>`,
    );
  }
  const barras = cerradas
    .map(
      (hora) =>
        `<rect x="${centro(hora) - ANCHO_BARRA_HORA / 2}" y="${y(hora.RealT)}" width="${ANCHO_BARRA_HORA}" ` +
        `height="${y(0) - y(hora.RealT)}" fill="${colores.principal}"><title>${hora.HoraInicio} a ${hora.HoraFin}: ` +
        `${formatear(hora.RealT, 0)} t, plan ${formatear(hora.PlanT, 0)} t</title></rect>`,
    )
    .join("");
  // El plan va encima de la barra, con un borde del color del panel que lo separa de la barra que lo cruza.
  const planes = horas
    .map((hora) =>
      [
        [colores.panel, 7],
        [colores.serieSecundaria, 3],
      ]
        .map(
          ([color, grosor]) =>
            `<line x1="${centro(hora) - ANCHO_PLAN_HORA / 2}" x2="${centro(hora) + ANCHO_PLAN_HORA / 2}" ` +
            `y1="${y(hora.PlanT)}" y2="${y(hora.PlanT)}" stroke="${color}" stroke-width="${grosor}"/>`,
        )
        .join(""),
    )
    .join("");
  const rotulosHora = horas
    .filter((hora) => hora.IdHora % 2 === 1)
    .map(
      (hora) =>
        `<text x="${centro(hora)}" y="${y0 + h + 18}" text-anchor="middle" font-size="12" fill="${colores.tintaSuave}">${hora.HoraInicio}</text>`,
    )
    .join("");
  const ultima = cerradas[cerradas.length - 1];
  const rotuloUltima =
    `<text x="${centro(ultima)}" y="${y(Math.max(ultima.RealT, ultima.PlanT)) - 8}" text-anchor="middle" font-size="13" ` +
    `font-weight="600" fill="${colores.tinta}">${formatear(ultima.RealT, 0)}</text>`;
  const leyenda =
    `<div class="leyenda-grafico"><span><i style="background:${colores.principal}"></i>Real de cada hora cerrada</span>` +
    `<span><i class="raya" style="background:${colores.serieSecundaria}"></i>Plan de la hora</span></div>`;
  const svg =
    `<svg class="abs" style="left:0;top:0" width="${PANEL_HORAS.w}" height="${PANEL_HORAS.h}" role="img" ` +
    `aria-label="Toneladas por hora contra el plan horario">${ejes.join("")}${barras}${planes}${rotuloUltima}${rotulosHora}</svg>`;
  return caja(
    PANEL_HORAS,
    `${svg}<p class="abs titulo-panel">Toneladas por hora contra el plan horario</p>${leyenda}`,
    "panel panel-horas",
  );
}

/**
 * Texto de un evento del turno, con lo que se sabía a la hora de corte.
 * @param {object} evento - fila de eventos.
 * @param {number} minutoCorte - minutos del turno al corte.
 * @returns {{hora: string, texto: string, enCurso: boolean}} la fila de la lista.
 */
function textoEvento(evento, minutoCorte) {
  const sujeto =
    evento.Equipos > EQUIPOS_PARA_NOMBRAR
      ? `${evento.Causa}: ${evento.Equipos} equipos`
      : `${evento.CodigosEquipo}: ${evento.Causa.toLowerCase()}`;
  // Un evento sin cerrar al corte no muestra su fin real, que todavía no se sabe; el programado, su fin previsto.
  if (evento.MinutoFin <= minutoCorte) {
    return {
      hora: evento.HoraInicio,
      texto: `${sujeto}, ${evento.MinutoFin - evento.MinutoInicio} min`,
      enCurso: false,
    };
  }
  const estado =
    evento.HoraFinPrevisto === null
      ? `en curso hace ${minutoCorte - evento.MinutoInicio} min`
      : `hasta las ${evento.HoraFinPrevisto}`;
  return { hora: evento.HoraInicio, texto: `${sujeto}, ${estado}`, enCurso: true };
}

/**
 * Panel de eventos del turno hasta el corte: el inicio y las paradas fuera del ciclo.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @returns {string} el panel posicionado.
 */
function panelEventos(datos, corte) {
  const turno = datos.consultas.turno[0];
  const minutoCorte = minutosAlCorte(corte);
  const eventos = datos.consultas.eventos
    .filter((evento) => evento.MinutoInicio < minutoCorte)
    .sort((a, b) => a.MinutoInicio - b.MinutoInicio || a.Causa.localeCompare(b.Causa))
    .map((evento) => textoEvento(evento, minutoCorte));
  const lista = [
    {
      hora: turno.HoraInicio,
      texto: `Inicio del turno ${turno.Letra}, flota de ${turno.Palas} palas y ${turno.Camiones} camiones`,
      enCurso: false,
    },
    ...eventos,
  ]
    .map(
      (evento) =>
        `<div class="fila-evento ${evento.enCurso ? "" : "suave"}"><span class="hora-evento">${evento.hora}</span>` +
        `<span>${escapar(evento.texto)}</span></div>`,
    )
    .join("");
  return caja(
    PANEL_EVENTOS,
    `<p class="titulo-panel">Eventos del turno hasta las ${corte.HoraCorte}</p><div class="lista-eventos">${lista}</div>`,
    "panel panel-eventos",
  );
}

/**
 * Titular de hallazgo de la página 2: cuántos equipos piden acción y cuál lleva el mayor desvío.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @returns {string} el titular.
 */
function titularEquipos(datos, corte) {
  const conAccion = new Set(filas(datos, "acciones", "IdHora", corte.IdHora).map((accion) => accion.IdEquipo)).size;
  const mayor = filas(datos, "equipos", "IdHora", corte.IdHora)
    .filter((equipo) => equipo.DesvioT !== null)
    .reduce((menor, equipo) => (equipo.DesvioT < menor.DesvioT ? equipo : menor));
  const desvio =
    mayor.DesvioT < 0
      ? `el mayor desvío es de ${mayor.CodigoEquipo}, ${formatear(-mayor.DesvioT, 0)} t bajo su plan al corte`
      : `todos van sobre su plan al corte; el más justo es ${mayor.CodigoEquipo}`;
  if (conAccion === 0) {
    return `Ningún equipo pide acción a las ${corte.HoraCorte}; ${desvio}`;
  }
  const sujeto = conAccion === 1 ? "1 equipo pide" : `${conAccion} equipos piden`;
  return `${sujeto} acción a las ${corte.HoraCorte}; ${desvio}`;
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
      cifras(datos, corte, colores) +
      tablaEquipos(datos, corte, colores) +
      panelHoras(datos, corte, colores) +
      panelEventos(datos, corte),
  };
}
