// Propósito : arma los 4 filtros del riel (Año, Mes, Zona y Agencia) como listas desplegables, con su lista
//             abierta a la derecha del riel. En Power BI cada uno es un slicer desplegable sobre el marco del SVG.
// Entradas  : las cajas de filtro de zonas.json, el estado de la URL y datos.json (meses y agencias).
// Salidas   : el marcado de los 4 campos y, si se pidió con ?panel=, el de la lista abierta.

import { MESES, ZONAS, caja, enlace, escapar, mesesElegibles } from "./comun.js";

const ALTO_OPCION = 32;
const ANCHO_LISTA = 280;
const X_LISTA = 236;
const MAXIMO_OPCIONES_VISIBLES = 22;
const FLECHA = '<span class="flecha" aria-hidden="true"></span>';

/**
 * Las agencias que puede elegir el filtro: las de la zona elegida, o todas, por zona y código.
 * @param {object} datos - datos.json.
 * @param {string} zona - la zona elegida, o cadena vacía.
 * @returns {{codigo: string, zona: string}[]} las agencias.
 */
function agenciasElegibles(datos, zona) {
  const unicas = new Map();
  for (const fila of datos.consultas.agencias) {
    unicas.set(fila.CodigoAgencia, fila.Zona);
  }
  return [...unicas]
    .map(([codigo, deZona]) => ({ codigo, zona: deZona }))
    .filter((agencia) => !zona || agencia.zona === zona)
    .sort((a, b) => a.zona.localeCompare(b.zona) || a.codigo.localeCompare(b.codigo));
}

/**
 * Una opción de la lista abierta.
 * @param {string} href - enlace al estado que deja la opción.
 * @param {string} texto - lo que se lee.
 * @param {boolean} esActual - si es la elegida.
 * @returns {string} el enlace.
 */
function opcion(href, texto, esActual) {
  return `<a class="opcion${esActual ? " elegido" : ""}" href="${href}">${escapar(texto)}</a>`;
}

/**
 * Las opciones de cada filtro, con su valor visible.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {Record<string, {valor: string, opciones: string[]}>} por etiqueta del filtro.
 */
function armarOpciones(estado, datos, pagina) {
  const meses = mesesElegibles(datos);
  const anios = [...new Set(meses.map((mes) => mes.anio))];
  const delAnio = meses.filter((mes) => String(mes.anio) === estado.anio);
  const agencias = agenciasElegibles(datos, estado.zona);
  const mayuscula = (texto) => texto[0].toUpperCase() + texto.slice(1);
  return {
    Año: {
      valor: estado.anio,
      opciones: anios.map((anio) =>
        opcion(enlace(estado, { anio: String(anio) }, pagina), String(anio), String(anio) === estado.anio),
      ),
    },
    Mes: {
      valor: mayuscula(MESES[Number(estado.mes) - 1]),
      opciones: delAnio.map((mes) =>
        opcion(
          enlace(estado, { mes: String(mes.mes) }, pagina),
          mayuscula(MESES[mes.mes - 1]),
          String(mes.mes) === estado.mes,
        ),
      ),
    },
    Zona: {
      valor: estado.zona || "Toda la red",
      opciones: ["", ...ZONAS].map((zona) =>
        opcion(enlace(estado, { zona, agencia: "" }, pagina), zona || "Toda la red", zona === estado.zona),
      ),
    },
    Agencia: {
      valor: estado.agencia || "Todas",
      opciones: [
        opcion(enlace(estado, { agencia: "" }, pagina), "Todas", !estado.agencia),
        ...agencias.map((agencia) =>
          opcion(
            enlace(estado, { agencia: agencia.codigo }, pagina),
            estado.zona ? agencia.codigo : `${agencia.codigo}, ${agencia.zona}`,
            agencia.codigo === estado.agencia,
          ),
        ),
      ],
    },
  };
}

/**
 * La lista abierta de un filtro, a la derecha del riel y a la altura de su campo.
 * @param {object} filtro - la caja del filtro en zonas.json.
 * @param {string[]} opciones - las opciones ya armadas.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el velo que cierra y la lista.
 */
function armarLista(filtro, opciones, estado, pagina) {
  const visibles = Math.min(opciones.length, MAXIMO_OPCIONES_VISIBLES);
  const alto = visibles * ALTO_OPCION + 12;
  const y = Math.min(filtro.y, 1080 - alto - 24);
  const cierre = `<a class="capa-cierre" href="${enlace(estado, {}, pagina)}" aria-label="Cerrar la lista"></a>`;
  return cierre + caja({ x: X_LISTA, y, w: ANCHO_LISTA, h: alto }, opciones.join(""), "lista-filtro superficie");
}

/**
 * Los 4 filtros del riel y, si está abierta, la lista de uno.
 * @param {object[]} filtros - zonas.json[].filtros de la página.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado.
 */
export function armarFiltros(filtros, estado, datos, pagina) {
  const opciones = armarOpciones(estado, datos, pagina);
  const campos = filtros
    .map((filtro) => {
      const { valor } = opciones[filtro.etiqueta];
      const abierto = estado.panel === filtro.etiqueta;
      const href = enlace(estado, { panel: abierto ? "" : filtro.etiqueta }, pagina);
      const elegido = ["Zona", "Agencia"].includes(filtro.etiqueta) && !["Toda la red", "Todas"].includes(valor);
      return caja(
        filtro.slicer,
        `<a class="campo${elegido ? " elegido" : ""}" href="${href}"><span>${escapar(valor)}</span>${FLECHA}</a>`,
      );
    })
    .join("");
  const abierto = filtros.find((filtro) => filtro.etiqueta === estado.panel);
  const lista = abierto ? armarLista(abierto, opciones[abierto.etiqueta].opciones, estado, pagina) : "";
  return campos + lista;
}
