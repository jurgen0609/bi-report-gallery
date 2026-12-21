// Propósito : arma los filtros Año y Mes de la fila bajo el titular como listas desplegables, con su lista
//             abierta debajo del campo, y a su derecha la línea de contexto con el período, las referencias y la
//             unidad. En Power BI cada filtro es un slicer desplegable sobre el marco del SVG.
// Entradas  : las cajas de filtro de zonas.json, el estado de la URL y datos.json (meses del año de corte).
// Salidas   : el marcado de los 2 campos, la línea de contexto y, si se pidió con ?panel=, el de la lista abierta.

import { ANIO, MESES, PANELES, caja, enlace, escapar, mayuscula, mesesElegibles, periodo } from "./comun.js";

const ALTO_OPCION = 32;
const ANCHO_LISTA = 200;
const SEPARACION_LISTA = 6;
const ZONA_CONTEXTO = { x: 566, y: 80, w: 990, h: 32 };
const FLECHA = '<span class="flecha" aria-hidden="true"></span>';

/**
 * Una opción de la lista abierta.
 * @param {string} href - enlace al estado con la opción elegida.
 * @param {string} texto - lo que se lee.
 * @param {boolean} esActual - si es la elegida.
 * @returns {string} el enlace.
 */
function opcion(href, texto, esActual) {
  return `<a class="opcion${esActual ? " elegido" : ""}" href="${href}">${escapar(texto)}</a>`;
}

/**
 * El valor y las opciones de cada filtro. El año es solo el de corte: el modelo trae los meses de un año.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {Record<string, {valor: string, opciones: string[]}>} un elemento por etiqueta.
 */
function armarOpciones(estado, datos, pagina) {
  return {
    Año: {
      valor: String(ANIO),
      opciones: [opcion(enlace(estado, {}, pagina), String(ANIO), true)],
    },
    Mes: {
      valor: mayuscula(MESES[estado.mes - 1]),
      opciones: mesesElegibles(datos).map((mes) =>
        opcion(enlace(estado, { mes }, pagina), mayuscula(MESES[mes - 1]), mes === estado.mes),
      ),
    },
  };
}

/**
 * La lista abierta de un filtro, con una capa transparente que la cierra al hacer clic fuera.
 * @param {object} filtro - la caja del filtro en zonas.json.
 * @param {string[]} opciones - el marcado de cada opción.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado de la capa y la lista.
 */
function armarLista(filtro, opciones, estado, pagina) {
  const zona = {
    x: filtro.slicer.x,
    y: filtro.slicer.y + filtro.slicer.h + SEPARACION_LISTA,
    w: Math.max(ANCHO_LISTA, filtro.slicer.w),
    h: opciones.length * ALTO_OPCION + 12,
  };
  const cierre = `<a class="capa-cierre" href="${enlace(estado, {}, pagina)}" aria-label="Cerrar la lista"></a>`;
  return cierre + caja(zona, opciones.join(""), "lista-filtro");
}

/**
 * La línea de contexto: qué período se lee, vs qué se compara y en qué unidad.
 * @param {number} mes - mes elegido.
 * @returns {string} el marcado.
 */
function armarContexto(mes) {
  const inicio = mes === 1 ? "Enero" : `Acumulado de ${periodo(mes)}`;
  const texto =
    `${inicio} de ${ANIO} vs el plan y el año pasado. Saldos y morosidad al cierre de ${MESES[mes - 1]}. ` +
    "Montos en millones de soles.";
  return caja(ZONA_CONTEXTO, `<p class="contexto-filtros">${escapar(texto)}</p>`);
}

/**
 * Los filtros de la página y su línea de contexto.
 * @param {object[]} filtros - zonas.json[].filtros de la página.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado de los campos, del contexto y de la lista abierta.
 */
export function armarFiltros(filtros, estado, datos, pagina) {
  const opciones = armarOpciones(estado, datos, pagina);
  const campos = filtros
    .map((filtro) => {
      const clave = PANELES[filtro.etiqueta];
      const abierto = estado.panel === clave;
      const href = enlace(estado, { panel: abierto ? "" : clave }, pagina);
      return caja(
        filtro.slicer,
        `<a class="campo" href="${href}"><span>${escapar(opciones[filtro.etiqueta].valor)}</span>${FLECHA}</a>`,
      );
    })
    .join("");
  const abierto = filtros.find((filtro) => PANELES[filtro.etiqueta] === estado.panel);
  const lista = abierto ? armarLista(abierto, opciones[abierto.etiqueta].opciones, estado, pagina) : "";
  return campos + armarContexto(estado.mes) + lista;
}
