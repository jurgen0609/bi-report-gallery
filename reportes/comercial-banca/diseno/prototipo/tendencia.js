// Propósito : dibuja la página 2, tendencia y equipo: las trece semanas de S28 a S40 contra meta, los ejecutivos
//             de la agencia elegida contra la mediana de sus pares (o, sin agencia, las colocaciones por zona) y
//             el tiempo de respuesta por producto.
// Entradas  : datos.json (semanas, avance, ejecutivos, pares, colocaciones, solicitudes y productos), el estado de
//             la URL y los colores de los tokens.
// Salidas   : el titular de hallazgo y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  FECHA_CORTE,
  PRODUCTOS,
  avisoMadurez,
  caja,
  celda,
  colorVarianza,
  conSigno,
  enlace,
  escapar,
  fechaCorta,
  formatear,
  madurez,
  nombreSemana,
  patronRayado,
  porcentaje,
} from "./comun.js";

const PANEL_TENDENCIA = { x: 24, y: 168, w: 1872, h: 380 };
const PANEL_EQUIPO = { x: 24, y: 560, w: 1401, h: 484 };
const PANEL_RESPUESTA = { x: 1437, y: 560, w: 459, h: 484 };
// La tendencia es fija, de S28 a S40 (C7): no se mueve con la semana elegida.
const PRIMERA_TENDENCIA = "2026-S28";
const ANCHO_TENDENCIA = 1824;
const ALTO_TENDENCIA = 286;
const BASE_TENDENCIA = 236;
const MARGEN_EJE = 56;
const ANCHO_META = 64;
const ANCHO_REAL = 36;
const ORDEN_CARTERA = ["Empresa", "Pyme", "Personas"];
const SEMANAS_EQUIPO = ["2026-S39", "2026-S40"];
const ANCHO_PUNTOS = 360;
const TECHO_INDICE = 400;
const ANCHO_FRANJA = 600;
const ANCHO_BARRA_RESPUESTA = 400;

// Trece semanas

/**
 * Las semanas de la tendencia con su fila de avance para los filtros.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {{semana: object, fila: object}[]} de S28 a S40.
 */
function semanasTendencia(datos, estado) {
  return datos.consultas.semanas
    .filter((semana) => semana.AnioIso === 2026 && semana.Clave >= PRIMERA_TENDENCIA)
    .sort((a, b) => a.Clave.localeCompare(b.Clave))
    .map((semana) => ({ semana, fila: celda(datos, "avance", semana.Clave, estado.zona, estado.producto) }));
}

/**
 * Las marcas de una semana: meta en contorno, real sólido (rayado en curso), año anterior como raya y el avance.
 * @param {{semana: object, fila: object}} actual - la semana y su avance.
 * @param {number} centro - x del centro de la semana.
 * @param {(valor: number) => number} altura - y de un monto.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la semana.
 */
function marcasSemana({ semana, fila }, centro, altura, colores) {
  const relleno = semana.EnCurso ? "url(#rayaTendencia)" : colores.principal;
  const meta = altura(fila.MetaCorte);
  const real = altura(fila.Monto);
  const previo = altura(fila.MontoPy);
  const etiqueta = `<text x="${centro}" y="${Math.min(meta, real, previo) - 10}" text-anchor="middle" font-size="14" font-weight="600" fill="${colores.tinta}">${porcentaje(fila.AvancePct)}</text>`;
  return (
    `<g><title>${semana.Etiqueta}: real ${formatear(fila.Monto, 1)}, meta ${formatear(fila.MetaCorte, 1)}, año anterior ${formatear(fila.MontoPy, 1)}</title>` +
    `<rect x="${centro - ANCHO_META / 2}" y="${meta}" width="${ANCHO_META}" height="${BASE_TENDENCIA - meta}" fill="none" stroke="${colores.tinta}" stroke-width="1.5"/>` +
    `<rect x="${centro - ANCHO_REAL / 2}" y="${real}" width="${ANCHO_REAL}" height="${BASE_TENDENCIA - real}" fill="${relleno}" stroke="${colores.principal}"/>` +
    `<line x1="${centro - ANCHO_META / 2 - 6}" y1="${previo}" x2="${centro + ANCHO_META / 2 + 6}" y2="${previo}" stroke="${colores.serieSecundaria}" stroke-width="3"/>` +
    `${etiqueta}</g>`
  );
}

/**
 * El gráfico de las trece semanas.
 * @param {{semana: object, fila: object}[]} semanas - de S28 a S40.
 * @param {string} elegida - clave de la semana elegida.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function graficoTendencia(semanas, elegida, colores) {
  const maximo = Math.max(...semanas.map(({ fila }) => Math.max(fila.Monto, fila.MetaCorte, fila.MontoPy)));
  const paso = maximo > 200 ? 100 : 20;
  const techo = Math.ceil((maximo * 1.12) / paso) * paso;
  const altura = (valor) => BASE_TENDENCIA - (valor * (BASE_TENDENCIA - 24)) / techo;
  const ancho = (ANCHO_TENDENCIA - MARGEN_EJE) / semanas.length;
  let rejilla = "";
  for (let valor = paso; valor <= techo; valor += paso) {
    rejilla +=
      `<line x1="${MARGEN_EJE}" y1="${altura(valor)}" x2="${ANCHO_TENDENCIA}" y2="${altura(valor)}" stroke="${colores.borde}"/>` +
      `<text x="${MARGEN_EJE - 10}" y="${altura(valor) + 4}" text-anchor="end" font-size="12" fill="${colores.tintaSuave}">${formatear(valor, 0)}</text>`;
  }
  const columnas = semanas
    .map((actual, indice) => {
      const centro = MARGEN_EJE + ancho * (indice + 0.5);
      const banda =
        actual.semana.Clave === elegida
          ? `<rect x="${centro - ancho / 2 + 4}" y="0" width="${ancho - 8}" height="${ALTO_TENDENCIA}" fill="${colores.lienzo}"/>`
          : "";
      const enCurso = actual.semana.EnCurso ? ", en curso" : "";
      const rotulo =
        `<text x="${centro}" y="${BASE_TENDENCIA + 20}" text-anchor="middle" font-size="13" font-weight="600" fill="${colores.tinta}">${nombreSemana(actual.semana)}${enCurso}</text>` +
        `<text x="${centro}" y="${BASE_TENDENCIA + 38}" text-anchor="middle" font-size="12" fill="${colores.tintaSuave}">${fechaCorta(actual.semana.Inicio)} al ${fechaCorta(actual.semana.Fin)}</text>`;
      return { banda, marcas: marcasSemana(actual, centro, altura, colores) + rotulo };
    })
    .reduce((suma, parte) => ({ banda: suma.banda + parte.banda, marcas: suma.marcas + parte.marcas }), {
      banda: "",
      marcas: "",
    });
  return (
    `<svg width="${ANCHO_TENDENCIA}" height="${ALTO_TENDENCIA}" role="img" aria-label="Desembolsos por semana contra meta, S28 a S40">` +
    `${patronRayado("rayaTendencia", colores.principal)}${columnas.banda}${rejilla}` +
    `<line x1="${MARGEN_EJE}" y1="${BASE_TENDENCIA}" x2="${ANCHO_TENDENCIA}" y2="${BASE_TENDENCIA}" stroke="${colores.tinta}"/>${columnas.marcas}</svg>`
  );
}

/**
 * El panel de la tendencia.
 * @param {{semana: object, fila: object}[]} semanas - de S28 a S40.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarTendencia(semanas, estado, colores) {
  const filtro = [estado.zona, estado.producto].filter(Boolean).join(", ");
  const fija = semanas.some(({ semana }) => semana.Clave === estado.semana)
    ? ""
    : " La semana elegida queda fuera: la tendencia es fija, de S28 a S40.";
  const contenido =
    `<p class="titulo-panel">Desembolsos por semana contra meta, S28 a S40${filtro ? `: ${escapar(filtro)}` : ""}</p>` +
    `<p class="sub-panel">Millones de soles. Real sólido, meta en contorno, año anterior en raya; la S40 va rayada, contra su meta a la fecha del ${FECHA_CORTE}.${fija}</p>` +
    `<div class="grafico">${graficoTendencia(semanas, estado.semana, colores)}</div>`;
  return caja(PANEL_TENDENCIA, contenido, "panel");
}

// Ejecutivos contra sus pares

/**
 * Un punto contra la mediana de los pares en un eje común donde 100 es la mediana.
 * @param {number} indice - valor del ejecutivo sobre la mediana, por 100.
 * @param {number} techo - fin del eje.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la fila.
 */
function puntoContraMediana(indice, techo, colores) {
  const escala = (ANCHO_PUNTOS - 12) / techo;
  const x = Math.min(indice, techo) * escala + 6;
  const punto =
    indice > techo
      ? `<path d="M${x - 9} 8L${x} 14L${x - 9} 20Z" fill="${colores.principal}"/>`
      : `<circle cx="${x}" cy="14" r="6" fill="${colores.principal}" stroke="#FFFFFF" stroke-width="2"/>`;
  return (
    `<svg width="${ANCHO_PUNTOS}" height="28" aria-hidden="true">` +
    `<line x1="6" y1="14" x2="${ANCHO_PUNTOS - 6}" y2="14" stroke="${colores.borde}"/>` +
    `<line x1="${100 * escala + 6}" y1="2" x2="${100 * escala + 6}" y2="26" stroke="${colores.tinta}" stroke-width="2"/>${punto}</svg>`
  );
}

/**
 * Las filas de ejecutivos de una agencia, por cartera y de mayor a menor monto.
 * @param {object} datos - datos.json.
 * @param {string} agencia - código de la agencia.
 * @returns {object[]} los ejecutivos con su mediana de pares.
 */
function ejecutivosDeAgencia(datos, agencia) {
  return datos.consultas.ejecutivos
    .filter((ejecutivo) => ejecutivo.CodigoAgencia === agencia)
    .map((ejecutivo) => {
      const par = datos.consultas.pares.find(
        (grupo) => grupo.Zona === ejecutivo.Zona && grupo.Cartera === ejecutivo.Cartera,
      );
      return { ...ejecutivo, par };
    })
    .sort((a, b) => ORDEN_CARTERA.indexOf(a.Cartera) - ORDEN_CARTERA.indexOf(b.Cartera) || b.Monto - a.Monto);
}

/**
 * El panel de ejecutivos de la agencia elegida contra la mediana de sus pares.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarEjecutivos(datos, estado, colores) {
  const ejecutivos = ejecutivosDeAgencia(datos, estado.agencia);
  const indices = ejecutivos.flatMap((ejecutivo) => [
    (100 * ejecutivo.Monto) / ejecutivo.par.MedianaMonto,
    (100 * ejecutivo.Operaciones) / ejecutivo.par.MedianaOperaciones,
  ]);
  const techo = Math.min(TECHO_INDICE, Math.max(200, Math.ceil(Math.max(...indices) / 50) * 50));
  const filas = ejecutivos
    .map((ejecutivo) => {
      const indiceMonto = (100 * ejecutivo.Monto) / ejecutivo.par.MedianaMonto;
      const indiceOperaciones = (100 * ejecutivo.Operaciones) / ejecutivo.par.MedianaOperaciones;
      return (
        `<div class="fila-equipo"><span class="col-codigo fuerte">${ejecutivo.CodigoEjecutivo}</span><span class="col-cartera">${ejecutivo.Cartera}</span>` +
        `${puntoContraMediana(indiceMonto, techo, colores)}<span class="col-cifra">${formatear(ejecutivo.Monto, 2)} <span class="suave">/ ${formatear(ejecutivo.par.MedianaMonto, 2)}</span></span>` +
        `${puntoContraMediana(indiceOperaciones, techo, colores)}<span class="col-cifra">${formatear(ejecutivo.Operaciones, 0)} <span class="suave">/ ${formatear(ejecutivo.par.MedianaOperaciones, 1)}</span></span></div>`
      );
    })
    .join("");
  const ventana = SEMANAS_EQUIPO.includes(estado.semana) ? "" : " La ventana es fija: vale para la S39 y la S40.";
  const encabezado =
    '<div class="fila-equipo encabezado"><span class="col-codigo">Ejecutivo</span><span class="col-cartera">Cartera</span>' +
    `<span class="col-puntos">Monto, mediana = 100 (eje hasta ${techo})</span><span class="col-cifra">M / mediana</span>` +
    `<span class="col-puntos">Operaciones, mediana = 100</span><span class="col-cifra">Ops. / mediana</span></div>`;
  const contenido =
    `<p class="titulo-panel">Ejecutivos de ${escapar(estado.agencia)} contra la mediana de sus pares, S36 a S39</p>` +
    `<p class="sub-panel">Pares: los ejecutivos de la misma cartera en ${escapar(estado.zona)}. No hay meta por ejecutivo: la raya es la mediana.${ventana}</p>` +
    `<div class="equipo">${encabezado}${filas}</div>` +
    `<a class="enlace-panel" href="${enlace(estado, { agencia: "" }, "p2")}">Quitar la agencia y ver las colocaciones por zona</a>`;
  return caja(PANEL_EQUIPO, contenido, "panel");
}

// Colocaciones por zona

/**
 * La franja de una zona: rango de sus agencias, su avance como punto y la línea de 100 %.
 * @param {object} fila - fila de colocaciones.
 * @param {{piso: number, techo: number}} eje - dominio del eje en porcentaje.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function franjaColocaciones(fila, eje, colores) {
  const x = (valor) => 8 + ((valor - eje.piso) * (ANCHO_FRANJA - 16)) / (eje.techo - eje.piso);
  return (
    `<svg width="${ANCHO_FRANJA}" height="32" aria-hidden="true">` +
    `<line x1="${x(100)}" y1="0" x2="${x(100)}" y2="32" stroke="${colores.tinta}" stroke-width="1.5"/>` +
    `<line x1="${x(fila.AvanceAgenciaMinimoPct)}" y1="16" x2="${x(fila.AvanceAgenciaMaximoPct)}" y2="16" stroke="${colores.serieSecundaria}" stroke-width="6" stroke-linecap="round"/>` +
    `<circle cx="${x(fila.AvancePct)}" cy="16" r="7" fill="${colores.principal}" stroke="#FFFFFF" stroke-width="2"/></svg>`
  );
}

/**
 * El panel de colocaciones contra meta por zona (K7), cuando no hay agencia elegida.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarColocaciones(datos, estado, colores) {
  const filas = [...datos.consultas.colocaciones].sort((a, b) =>
    a.Zona === null ? -1 : b.Zona === null ? 1 : a.Zona.localeCompare(b.Zona),
  );
  const piso = Math.floor(Math.min(...filas.map((fila) => fila.AvanceAgenciaMinimoPct)) - 1);
  const techo = Math.ceil(Math.max(...filas.map((fila) => fila.AvanceAgenciaMaximoPct)) + 1);
  const cuerpo = filas
    .map((fila) => {
      const clase = fila.Zona === null ? " referencia" : fila.Zona === estado.zona ? " elegida" : "";
      return (
        `<div class="fila-colocacion${clase}"><span class="col-zona">${escapar(fila.Zona ?? "Toda la red")}</span>` +
        `${franjaColocaciones(fila, { piso, techo }, colores)}` +
        `<span class="col-cifra">${formatear(fila.Saldo, 1)}</span><span class="col-cifra">${formatear(fila.Meta, 1)}</span>` +
        `<span class="col-cifra fuerte">${porcentaje(fila.AvancePct)}</span>` +
        `<span class="col-rango">${formatear(fila.AvanceAgenciaMinimoPct, 1)} a ${porcentaje(fila.AvanceAgenciaMaximoPct)}</span></div>`
      );
    })
    .join("");
  const encabezado =
    `<div class="fila-colocacion encabezado"><span class="col-zona"></span><span class="col-franja">Eje de ${piso} % a ${techo} %; la línea es el 100 %</span>` +
    '<span class="col-cifra">Saldo</span><span class="col-cifra">Meta</span><span class="col-cifra">Avance</span><span class="col-rango">Agencias</span></div>';
  const contenido =
    `<p class="titulo-panel">Colocaciones a fin de setiembre contra meta, por zona</p>` +
    `<p class="sub-panel">Saldo de setiembre de 2026 sobre su meta de saldo, millones de soles; no cambia con la semana. Punto: la zona. Franja: de su agencia más baja a la más alta. Elige una agencia para ver sus ejecutivos.</p>` +
    `<div class="colocaciones">${encabezado}${cuerpo}</div>`;
  return caja(PANEL_EQUIPO, contenido, "panel");
}

// Tiempo de respuesta

/**
 * Las dos líneas de una cohorte madura: % en estándar con su ΔPY y el promedio de días.
 * @param {object} solicitud - fila de solicitudes del producto.
 * @param {number|null} previo - % en estándar del año anterior, o null si no se compara.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de las líneas.
 */
function lecturaRespuesta(solicitud, previo, colores) {
  const enEstandar = solicitud.EnEstandarPct;
  let delta = "";
  let diasPrevios = "";
  if (previo !== null) {
    const color = colorVarianza(enEstandar - previo, colores);
    delta = `; año anterior ${porcentaje(previo)}, <span class="fuerte" style="color:${color}">${conSigno(enEstandar - previo, 1)} pp</span>`;
    diasPrevios = ` (año anterior ${formatear(solicitud.RespuestaPyDias, 1)})`;
  }
  return (
    `<p class="linea-respuesta"><span class="fuerte">${porcentaje(enEstandar)}</span> en estándar${delta}</p>` +
    `<p class="linea-respuesta suave">Promedio ${formatear(solicitud.RespuestaDias, 1)} días${diasPrevios}</p>`
  );
}

/**
 * Las dos líneas de una cohorte sin madurar: la cifra atenuada y el aviso, sin año anterior.
 * @param {object} solicitud - fila de solicitudes del producto.
 * @param {number} decididaPct - porcentaje de decididas de la cohorte.
 * @returns {string} el marcado de las líneas.
 */
function lecturaSinMadurar(solicitud, decididaPct) {
  const cifra =
    solicitud.EnEstandarPct === null
      ? "Sin decididas"
      : `${porcentaje(solicitud.EnEstandarPct)} en estándar, promedio ${formatear(solicitud.RespuestaDias, 1)} días`;
  return `<p class="linea-respuesta atenuado">${cifra}</p><p class="linea-respuesta">${avisoMadurez(decididaPct)}</p>`;
}

/**
 * Un producto del panel de respuesta: % en estándar contra el año anterior y promedio de días.
 * @param {object} solicitud - fila de solicitudes del producto.
 * @param {object} producto - fila de productos.
 * @param {object} contexto - semana, estado y colores.
 * @returns {string} el marcado del producto.
 */
function bloqueRespuesta(solicitud, producto, { semana, estado, colores }) {
  const { decididaPct, esMadura } = madurez(solicitud);
  const enEstandar = solicitud.EnEstandarPct;
  const previo = esMadura && semana.ConPy ? solicitud.EnEstandarPyPct : null;
  const escala = ANCHO_BARRA_RESPUESTA / 100;
  const marca =
    previo === null
      ? ""
      : `<rect x="${previo * escala - 1.5}" y="0" width="3" height="22" fill="${colores.serieSecundaria}"/>`;
  const lectura = esMadura ? lecturaRespuesta(solicitud, previo, colores) : lecturaSinMadurar(solicitud, decididaPct);
  const atenuado = estado.producto && estado.producto !== producto.Producto ? " atenuada" : "";
  const dias = producto.EstandarDias === 1 ? "1 día hábil" : `${producto.EstandarDias} días hábiles`;
  return (
    `<div class="bloque-respuesta${atenuado}"><p class="cabeza-respuesta"><span class="fuerte">${producto.Producto}</span><span class="suave">estándar ${dias}</span></p>` +
    `<svg class="${esMadura ? "" : "atenuado"}" width="${ANCHO_BARRA_RESPUESTA}" height="22" aria-hidden="true"><rect x="0" y="6" width="${ANCHO_BARRA_RESPUESTA}" height="10" fill="${colores.lienzo}"/>` +
    `<rect x="0" y="6" width="${(enEstandar ?? 0) * escala}" height="10" fill="${colores.principal}"/>${marca}</svg>${lectura}</div>`
  );
}

/**
 * El panel de tiempo de respuesta por producto (K6) de la cohorte de la semana elegida.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarRespuesta(datos, estado, semana, colores) {
  const bloques = PRODUCTOS.map((nombre) => {
    const producto = datos.consultas.productos.find((fila) => fila.Producto === nombre);
    const solicitud = celda(datos, "solicitudes", semana.Clave, estado.zona, nombre);
    return bloqueRespuesta(solicitud, producto, { semana, estado, colores });
  }).join("");
  const lugar = estado.zona ? `, ${estado.zona}` : "";
  const contenido =
    `<p class="titulo-panel">Tiempo de respuesta por producto${escapar(lugar)}</p>` +
    `<p class="sub-panel">Cohorte de la ${nombreSemana(semana)}: decididas dentro del estándar del producto; la raya es el año anterior.</p>` +
    `<div class="respuesta">${bloques}</div>`;
  return caja(PANEL_RESPUESTA, contenido, "panel");
}

// Página

/**
 * Titular de hallazgo de la página 2: el rango de las semanas cerradas y la semana en curso.
 * @param {{semana: object, fila: object}[]} semanas - de S28 a S40.
 * @param {object} estado - estado de la URL.
 * @returns {string} el titular.
 */
export function armarTitularTendencia(semanas, estado) {
  const cerradas = semanas.filter(({ semana }) => !semana.EnCurso);
  const ordenadas = [...cerradas].sort((a, b) => a.fila.AvancePct - b.fila.AvancePct);
  const minima = ordenadas[0];
  const maxima = ordenadas[ordenadas.length - 1];
  const enCurso = semanas.find(({ semana }) => semana.EnCurso);
  const lugar = [estado.zona, estado.producto].filter(Boolean).join(", ");
  const inicio = lugar ? `${lugar}: de S28 a S39` : "De S28 a S39";
  return (
    `${inicio}, el avance fue de ${porcentaje(minima.fila.AvancePct)} (${nombreSemana(minima.semana)}) a ` +
    `${porcentaje(maxima.fila.AvancePct)} (${nombreSemana(maxima.semana)}); la ${nombreSemana(enCurso.semana)} va en ${porcentaje(enCurso.fila.AvancePct)} a la fecha`
  );
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarTendenciaEquipo(datos, estado, colores) {
  const semanas = semanasTendencia(datos, estado);
  const semana = datos.consultas.semanas.find((candidata) => candidata.Clave === estado.semana);
  const equipo = estado.agencia
    ? dibujarEjecutivos(datos, estado, colores)
    : dibujarColocaciones(datos, estado, colores);
  return {
    titular: armarTitularTendencia(semanas, estado),
    contenido: dibujarTendencia(semanas, estado, colores) + equipo + dibujarRespuesta(datos, estado, semana, colores),
  };
}
