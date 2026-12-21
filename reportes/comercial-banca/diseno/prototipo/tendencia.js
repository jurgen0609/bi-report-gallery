// Propósito : dibuja la página 2, tendencia y equipo: las 12 semanas cerradas hasta la elegida (más la semana en
//             curso con setiembre de 2026) con su selector de producto, los ejecutivos de la agencia elegida contra
//             sus pares (o las colocaciones por zona sin agencia) y el tiempo de respuesta por producto.
// Entradas  : datos.json (semanas, prorrateo, avance, solicitudes, ejecutivos, pares, colocaciones y productos), el
//             estado de la URL y los colores de los tokens.
// Salidas   : el titular, la bajada y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  PRODUCTOS,
  SEMANAS_SERIE,
  avisoMadurez,
  caja,
  celda,
  chipVarianza,
  enlace,
  escapar,
  fechaCompleta,
  fechaCorta,
  formatear,
  leerSemana,
  madurez,
  patronRayado,
  porcentaje,
  rangoSemana,
  semanaEnCurso,
  semanasHasta,
} from "./comun.js";

const PANEL_TENDENCIA = { x: 272, y: 120, w: 1624, h: 408 };
const PANEL_EQUIPO = { x: 272, y: 540, w: 1215, h: 492 };
const PANEL_RESPUESTA = { x: 1499, y: 540, w: 397, h: 492 };
const ANCHO_TENDENCIA = 1576;
const ALTO_TENDENCIA = 290;
const BASE_TENDENCIA = 244;
const MARGEN_EJE = 56;
const ANCHO_META = 56;
const ANCHO_REAL = 32;
const ORDEN_CARTERA = ["Empresa", "Pyme", "Personas"];
// Ventana fija de los ejecutivos (D23): las 4 semanas cerradas hasta la S39.
const VENTANA_EQUIPO = "del 31/08 al 27/09";
const SEMANA_VENTANA = "2026-S39";
const ANCHO_PUNTOS = 300;
const TECHO_INDICE = 400;
const ANCHO_FRANJA = 520;
const ANCHO_BARRA_RESPUESTA = 349;
const LARGO_MAXIMO_TITULAR = 90;

// Tendencia

/**
 * Las semanas de la tendencia con su fila de avance para la zona y el producto del selector.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{semana: object, fila: object}[]} las semanas cerradas y, si la hay, la en curso.
 */
function semanasTendencia(datos, estado, semana) {
  const enCurso = semanaEnCurso(datos, semana);
  const semanas = [...semanasHasta(datos, semana).map((otra) => leerSemana(datos, otra.Clave)), enCurso].filter(
    Boolean,
  );
  return semanas.map((otra) => ({ semana: otra, fila: celda(datos, "avance", otra.Clave, estado.zona, estado.tprod) }));
}

/**
 * Las marcas de una semana: meta en contorno, real sólido (rayado en curso), año pasado como raya y el avance.
 * @param {{semana: object, fila: object}} actual - la semana y su avance.
 * @param {number} centro - x del centro de la semana.
 * @param {(valor: number) => number} altura - y de un monto.
 * @returns {string} el SVG de la semana.
 */
function marcasSemana({ semana, fila }, centro, altura) {
  // El estilo en línea pisa la regla `.real`; un atributo `fill` no.
  const relleno = semana.EnCurso ? 'style="fill:url(#rayaTendencia)"' : "";
  const real = altura(fila.Monto);
  const meta = semana.ConMeta
    ? `<rect class="meta-contorno" x="${centro - ANCHO_META / 2}" y="${altura(fila.MetaCorte)}" width="${ANCHO_META}" height="${BASE_TENDENCIA - altura(fila.MetaCorte)}"/>`
    : "";
  const previo = semana.ConPy
    ? `<line class="previo" x1="${centro - ANCHO_META / 2 - 5}" y1="${altura(fila.MontoPy)}" x2="${centro + ANCHO_META / 2 + 5}" y2="${altura(fila.MontoPy)}"/>`
    : "";
  const tope = Math.min(
    real,
    semana.ConMeta ? altura(fila.MetaCorte) : real,
    semana.ConPy ? altura(fila.MontoPy) : real,
  );
  const rotulo = semana.ConMeta ? porcentaje(fila.AvancePct) : formatear(fila.Monto, 1);
  return (
    `<g><title>Semana del ${rangoSemana(semana)}: real ${formatear(fila.Monto, 1)}</title>${meta}` +
    `<rect class="real" ${relleno} x="${centro - ANCHO_REAL / 2}" y="${real}" width="${ANCHO_REAL}" height="${BASE_TENDENCIA - real}"/>` +
    `${previo}<text class="rotulo-avance" x="${centro}" y="${tope - 10}">${rotulo}</text></g>`
  );
}

/**
 * El gráfico de las semanas, con la elegida sobre una banda.
 * @param {{semana: object, fila: object}[]} semanas - las semanas de la tendencia.
 * @param {string} elegida - clave de la semana elegida.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function graficoTendencia(semanas, elegida, colores) {
  const maximo = Math.max(
    ...semanas.map(({ semana, fila }) =>
      Math.max(fila.Monto, semana.ConMeta ? fila.MetaCorte : 0, semana.ConPy ? fila.MontoPy : 0),
    ),
  );
  const paso = maximo > 200 ? 100 : maximo > 40 ? 20 : 5;
  const techo = Math.ceil((maximo * 1.15) / paso) * paso;
  const altura = (valor) => BASE_TENDENCIA - (valor * (BASE_TENDENCIA - 28)) / techo;
  const ancho = (ANCHO_TENDENCIA - MARGEN_EJE) / semanas.length;
  let rejilla = "";
  for (let valor = paso; valor <= techo; valor += paso) {
    rejilla +=
      `<line class="rejilla" x1="${MARGEN_EJE}" y1="${altura(valor)}" x2="${ANCHO_TENDENCIA}" y2="${altura(valor)}"/>` +
      `<text class="eje" x="${MARGEN_EJE - 10}" y="${altura(valor) + 4}" text-anchor="end">${formatear(valor, 0)}</text>`;
  }
  let bandas = "";
  let marcas = "";
  semanas.forEach((actual, indice) => {
    const centro = MARGEN_EJE + ancho * (indice + 0.5);
    if (actual.semana.Clave === elegida) {
      bandas += `<rect class="banda" x="${centro - ancho / 2 + 4}" y="0" width="${ancho - 8}" height="${ALTO_TENDENCIA}" rx="8"/>`;
    }
    const fecha = `${fechaCorta(actual.semana.Inicio)} al ${fechaCorta(actual.semana.Fin)}`;
    const nota = actual.semana.EnCurso ? "en curso" : "";
    marcas +=
      marcasSemana(actual, centro, altura) +
      `<text class="eje fuerte" x="${centro}" y="${BASE_TENDENCIA + 22}" text-anchor="middle">${fecha}</text>` +
      (nota ? `<text class="eje" x="${centro}" y="${BASE_TENDENCIA + 40}" text-anchor="middle">${nota}</text>` : "");
  });
  return (
    `<svg width="${ANCHO_TENDENCIA}" height="${ALTO_TENDENCIA}" role="img" aria-label="Desembolsos por semana contra la meta">` +
    `${patronRayado("rayaTendencia", colores.principal, colores.panel)}${bandas}${rejilla}` +
    `<line class="base" x1="${MARGEN_EJE}" y1="${BASE_TENDENCIA}" x2="${ANCHO_TENDENCIA}" y2="${BASE_TENDENCIA}"/>${marcas}</svg>`
  );
}

/**
 * El selector de producto de la tendencia: filtra solo este gráfico.
 * @param {object} estado - estado de la URL.
 * @returns {string} los botones.
 */
function selectorProducto(estado) {
  return `<div class="selector" data-bloque="selector">${["", ...PRODUCTOS]
    .map((producto) => {
      const activo = estado.tprod === producto;
      const href = enlace(estado, { tprod: producto }, "p2");
      return `<a class="opcion-selector${activo ? " activo" : ""}" href="${href}" aria-pressed="${activo}">${producto || "Todos"}</a>`;
    })
    .join("")}</div>`;
}

/**
 * El panel de la tendencia.
 * @param {{semana: object, fila: object}[]} semanas - las semanas de la tendencia.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarTendencia(semanas, estado, colores) {
  const conMeta = semanas[0].semana.ConMeta;
  const lugar = estado.zona ? `, ${estado.zona}` : "";
  const enCurso = semanas.some(({ semana }) => semana.EnCurso) ? "; rayada, en curso" : "";
  const sub = conMeta
    ? `Barra, real; contorno, meta; raya, año pasado${enCurso}`
    : "2025 no tiene meta ni año previo: solo el real";
  const contenido =
    `<div class="cabeza-panel"><div><h2>Desembolsado por semana contra la meta${escapar(lugar)}</h2>` +
    `<p class="sub" data-prosa>${escapar(sub)}</p></div>${selectorProducto(estado)}</div>` +
    `<div class="grafico">${graficoTendencia(semanas, estado.semana, colores)}</div>`;
  return caja(PANEL_TENDENCIA, contenido, "superficie panel", 'data-bloque="tendencia"');
}

// Ejecutivos contra sus pares

/**
 * Un punto contra la mediana de los pares en un eje común donde 100 es la mediana.
 * @param {number} indice - valor del ejecutivo sobre la mediana, por 100.
 * @param {number} techo - fin del eje.
 * @returns {string} el SVG de la fila.
 */
function puntoContraMediana(indice, techo) {
  const escala = (ANCHO_PUNTOS - 12) / techo;
  const x = Math.min(indice, techo) * escala + 6;
  const punto =
    indice > techo
      ? `<path class="punto-foco" d="M${x - 9} 8L${x} 14L${x - 9} 20Z"/>`
      : `<circle class="punto-foco" cx="${x}" cy="14" r="6"/>`;
  return (
    `<svg width="${ANCHO_PUNTOS}" height="28" aria-hidden="true"><line class="rejilla" x1="6" y1="14" x2="${ANCHO_PUNTOS - 6}" y2="14"/>` +
    `<line class="mediana" x1="${100 * escala + 6}" y1="2" x2="${100 * escala + 6}" y2="26"/>${punto}</svg>`
  );
}

/**
 * Las filas de ejecutivos de una agencia, por cartera y de mayor a menor monto.
 * @param {object} datos - datos.json.
 * @param {string} agencia - código de la agencia.
 * @returns {object[]} los ejecutivos con la mediana de sus pares.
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
 * @returns {string} el marcado del panel.
 */
function dibujarEjecutivos(datos, estado) {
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
        `<div class="fila-equipo"><span class="fuerte">${ejecutivo.CodigoEjecutivo}</span><span>${ejecutivo.Cartera}</span>` +
        `${puntoContraMediana(indiceMonto, techo)}<span class="num">${formatear(ejecutivo.Monto, 2)} <span class="suave">/ ${formatear(ejecutivo.par.MedianaMonto, 2)}</span></span>` +
        `${puntoContraMediana(indiceOperaciones, techo)}<span class="num">${formatear(ejecutivo.Operaciones, 0)} <span class="suave">/ ${formatear(ejecutivo.par.MedianaOperaciones, 1)}</span></span></div>`
      );
    })
    .join("");
  const fija = estado.semana === SEMANA_VENTANA ? "" : "; no cambia con el mes";
  const encabezado =
    '<div class="fila-equipo encabezado"><span>Ejecutivo</span><span>Cartera</span>' +
    `<span>Monto; la raya es la mediana</span><span class="num">M / mediana</span>` +
    `<span>Operaciones</span><span class="num">Op. / mediana</span></div>`;
  const contenido =
    `<h2>Ejecutivos de ${escapar(estado.agencia)} contra sus pares, ${VENTANA_EQUIPO}</h2>` +
    `<p class="sub" data-prosa>Pares: misma cartera y zona; sin meta por ejecutivo${fija}</p>` +
    `<div class="equipo">${encabezado}${filas}</div>`;
  return caja(PANEL_EQUIPO, contenido, "superficie panel", 'data-bloque="equipo"');
}

// Colocaciones por zona

/**
 * La franja de una zona: rango de sus agencias, su avance como punto y la línea de 100 %.
 * @param {object} fila - fila de colocaciones.
 * @param {{piso: number, techo: number}} eje - dominio del eje en porcentaje.
 * @returns {string} el SVG.
 */
function franjaColocaciones(fila, eje) {
  const x = (valor) => 8 + ((valor - eje.piso) * (ANCHO_FRANJA - 16)) / (eje.techo - eje.piso);
  return (
    `<svg width="${ANCHO_FRANJA}" height="32" aria-hidden="true"><line class="meta" x1="${x(100)}" y1="0" x2="${x(100)}" y2="32"/>` +
    `<line class="franja" x1="${x(fila.AvanceAgenciaMinimoPct)}" y1="16" x2="${x(fila.AvanceAgenciaMaximoPct)}" y2="16"/>` +
    `<circle class="punto-foco" cx="${x(fila.AvancePct)}" cy="16" r="7"/></svg>`
  );
}

/**
 * El panel de colocaciones contra meta por zona, cuando no hay agencia elegida.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {string} el marcado del panel.
 */
function dibujarColocaciones(datos, estado) {
  const filas = [...datos.consultas.colocaciones].sort((a, b) =>
    a.Zona === null ? -1 : b.Zona === null ? 1 : a.Zona.localeCompare(b.Zona),
  );
  const piso = Math.floor(Math.min(...filas.map((fila) => fila.AvanceAgenciaMinimoPct)) - 1);
  const techo = Math.ceil(Math.max(...filas.map((fila) => fila.AvanceAgenciaMaximoPct)) + 1);
  const cuerpo = filas
    .map((fila) => {
      const clase = fila.Zona === null ? " referencia" : fila.Zona === estado.zona ? " elegida" : "";
      return (
        `<div class="fila-colocacion${clase}"><span>${escapar(fila.Zona ?? "Toda la red")}</span>${franjaColocaciones(fila, { piso, techo })}` +
        `<span class="num">${formatear(fila.Saldo, 1)}</span><span class="num">${formatear(fila.Meta, 1)}</span>` +
        `<span class="num fuerte">${porcentaje(fila.AvancePct)}</span>` +
        `<span class="num suave">${formatear(fila.AvanceAgenciaMinimoPct, 1)} a ${porcentaje(fila.AvanceAgenciaMaximoPct)}</span></div>`
      );
    })
    .join("");
  const encabezado =
    `<div class="fila-colocacion encabezado"><span></span><span>De ${piso} % a ${techo} %; la línea es la meta</span>` +
    '<span class="num">Saldo</span><span class="num">Meta</span><span class="num">Avance</span><span class="num">Agencias</span></div>';
  const contenido =
    "<h2>Colocaciones a fin de setiembre contra su meta, por zona</h2>" +
    '<p class="sub" data-prosa>Fija en el mes; una agencia muestra sus ejecutivos</p>' +
    `<div class="colocaciones">${encabezado}${cuerpo}</div>`;
  return caja(PANEL_EQUIPO, contenido, "superficie panel", 'data-bloque="equipo"');
}

// Tiempo de respuesta

/**
 * Un producto del panel de respuesta: el porcentaje en plazo contra el año pasado y el promedio de días.
 * @param {object} solicitud - fila de solicitudes del producto.
 * @param {object} producto - fila de productos.
 * @param {object} semana - la semana elegida.
 * @returns {string} el marcado del producto.
 */
function bloqueRespuesta(solicitud, producto, semana) {
  const { decididaPct, esMadura } = madurez(solicitud);
  const enPlazo = solicitud.EnEstandarPct;
  const previo = esMadura && semana.ConPy ? solicitud.EnEstandarPyPct : null;
  const escala = ANCHO_BARRA_RESPUESTA / 100;
  const marca =
    previo === null ? "" : `<rect class="marca-previo" x="${previo * escala - 1.5}" y="0" width="3" height="22"/>`;
  const plazo = producto.EstandarDias === 1 ? "1 día hábil" : `${producto.EstandarDias} días hábiles`;
  let lectura = `<p class="linea-respuesta">${avisoMadurez(decididaPct)}</p>`;
  if (esMadura) {
    const comparacion =
      previo === null ? "" : chipVarianza(enPlazo - previo, `${formatear(Math.abs(enPlazo - previo), 1)} puntos`);
    const diasPrevios = previo === null ? "" : `; año pasado ${formatear(solicitud.RespuestaPyDias, 1)}`;
    lectura =
      `<p class="linea-respuesta num"><b>${porcentaje(enPlazo)}</b> en plazo ${comparacion}</p>` +
      `<p class="linea-respuesta etq num">Promedio ${formatear(solicitud.RespuestaDias, 1)} días${diasPrevios}</p>`;
  }
  return (
    `<div class="bloque-respuesta${esMadura ? "" : " atenuado"}"><p class="cabeza-respuesta"><b>${producto.Producto}</b><span class="etq">plazo: ${plazo}</span></p>` +
    `<svg width="${ANCHO_BARRA_RESPUESTA}" height="22" aria-hidden="true"><rect class="pista-barra" x="0" y="6" width="${ANCHO_BARRA_RESPUESTA}" height="10" rx="5"/>` +
    `<rect class="contexto" x="0" y="6" width="${(enPlazo ?? 0) * escala}" height="10" rx="5"/>${marca}</svg>${lectura}</div>`
  );
}

/**
 * El panel de tiempo de respuesta por producto de toda la red, de las solicitudes que entraron en la semana elegida.
 * @param {object} datos - datos.json.
 * @param {object} semana - la semana elegida.
 * @returns {string} el marcado del panel.
 */
function dibujarRespuesta(datos, semana) {
  const bloques = PRODUCTOS.map((nombre) => {
    const producto = datos.consultas.productos.find((fila) => fila.Producto === nombre);
    return bloqueRespuesta(celda(datos, "solicitudes", semana.Clave, null, nombre), producto, semana);
  }).join("");
  const contenido =
    "<h2>Tiempo de respuesta por producto</h2>" +
    '<p class="sub" data-prosa>Toda la red. En plazo; la raya, el año pasado</p>' +
    `<div class="respuesta">${bloques}</div>`;
  return caja(PANEL_RESPUESTA, contenido, "superficie panel", 'data-bloque="respuesta"');
}

// Página

/**
 * Titular de hallazgo de la página 2: la primera variante que entra en 90 caracteres.
 * @param {{semana: object, fila: object}[]} semanas - las semanas de la tendencia.
 * @param {object} estado - estado de la URL.
 * @returns {string} el titular.
 */
export function armarTitularTendencia(semanas, estado) {
  const cerradas = semanas.filter(({ semana }) => !semana.EnCurso);
  const enCurso = semanas.find(({ semana }) => semana.EnCurso);
  let lugar = "la red";
  if (estado.zona && estado.tprod) {
    lugar = `${estado.tprod} en ${estado.zona}`;
  } else if (estado.zona || estado.tprod) {
    lugar = estado.zona || estado.tprod;
  }
  const mayuscula = lugar[0].toUpperCase() + lugar.slice(1);
  let variantes;
  if (!cerradas[0].semana.ConMeta) {
    const montos = cerradas.map(({ fila }) => fila.Monto);
    variantes = [
      `En ${SEMANAS_SERIE} semanas de 2025, ${lugar} desembolsó entre ${formatear(Math.min(...montos), 1)} M y ${formatear(Math.max(...montos), 1)} M por semana`,
      `${mayuscula} desembolsó entre ${formatear(Math.min(...montos), 1)} M y ${formatear(Math.max(...montos), 1)} M por semana`,
    ];
  } else {
    const avances = cerradas.map(({ fila }) => fila.AvancePct);
    const rango = `entre ${porcentaje(Math.min(...avances))} y ${porcentaje(Math.max(...avances))}`;
    const actual = enCurso ? `; la semana en curso, ${porcentaje(enCurso.fila.AvancePct)}` : "";
    variantes = [
      `En ${SEMANAS_SERIE} semanas, ${lugar} cumplió ${rango} de su meta${actual}`,
      `En ${SEMANAS_SERIE} semanas, ${lugar} cumplió ${rango} de su meta semanal`,
      `${mayuscula} cumplió ${rango} de su meta en ${SEMANAS_SERIE} semanas`,
    ];
  }
  return variantes.find((texto) => texto.length <= LARGO_MAXIMO_TITULAR) ?? variantes[variantes.length - 1];
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, bajada: string, contenido: string}} los textos y el marcado de la página.
 */
export function dibujarTendenciaEquipo(datos, estado, colores) {
  const semana = leerSemana(datos, estado.semana);
  const semanas = semanasTendencia(datos, estado, semana);
  const equipo = estado.agencia ? dibujarEjecutivos(datos, estado) : dibujarColocaciones(datos, estado);
  const primera = semanas[0].semana;
  return {
    titular: armarTitularTendencia(semanas, estado),
    bajada: `Semanas del ${fechaCorta(primera.Inicio)} al ${fechaCompleta(semana.Fin)}, en millones de soles`,
    contenido: dibujarTendencia(semanas, estado, colores) + equipo + dibujarRespuesta(datos, semana),
  };
}
