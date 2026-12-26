// Propósito : arma los filtros Año, Mes, Servicio y Grupo de la fila bajo el titular como listas desplegables, y a su
//             derecha la línea de contexto con el período. En Power BI cada filtro es un slicer sobre el marco del SVG.
// Entradas  : las cajas de filtro de zonas.json, el estado de la URL y los datos indexados.
// Salidas   : el marcado de los 4 campos, la línea de contexto y, si se pidió con ?panel=, el de la lista abierta.

import {
  MESES,
  PANELES,
  PERSONAL,
  caja,
  cierresElegibles,
  enlace,
  escapar,
  fecharCierre,
  mayuscula,
  nombrarServicio,
  nombrarVentana,
} from "./comun.js";

const ALTO_OPCION = 32;
const ANCHO_LISTA = 180;
const SEPARACION_LISTA = 6;
const ZONA_CONTEXTO = { x: 952, y: 80, w: 944, h: 32 };
const FLECHA = '<span class="flecha" aria-hidden="true"></span>';
const TODOS = "Todos";
const leerAnio = (cierre) => Math.floor(cierre / 100);

/**
 * El valor de cada filtro y sus opciones: el cambio que hace cada una y lo que se lee.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - de indexarDatos.
 * @returns {Record<string, {valor: string, opciones: {texto: string, cambio: object}[]}>} un elemento por etiqueta.
 */
function armarOpciones(estado, datos) {
  const cierres = cierresElegibles(datos);
  const anio = leerAnio(estado.cierre);
  // Al cambiar de año se conserva el mes; si ese año no lo tiene, queda el último.
  const elegirCierre = (nuevo) =>
    Math.min(nuevo * 100 + (estado.cierre % 100), Math.max(...cierres.filter((cierre) => leerAnio(cierre) === nuevo)));
  const nombrarMes = (cierre) => mayuscula(MESES[(cierre % 100) - 1]);
  const nombrarGrupo = (grupo) => (grupo ? mayuscula(PERSONAL[grupo].plural) : TODOS);
  const nombrar = (servicio) => (servicio ? nombrarServicio(datos, servicio) : TODOS);
  return {
    Año: {
      valor: String(anio),
      opciones: [...new Set(cierres.map(leerAnio))].map((opcion) => ({
        texto: String(opcion),
        cambio: { cierre: elegirCierre(opcion) },
      })),
    },
    Mes: {
      valor: nombrarMes(estado.cierre),
      opciones: cierres
        .filter((cierre) => leerAnio(cierre) === anio)
        .map((cierre) => ({ texto: nombrarMes(cierre), cambio: { cierre } })),
    },
    Servicio: {
      valor: nombrar(estado.servicio),
      opciones: [0, ...datos.servicios.map((fila) => fila.IdServicio)].map((servicio) => ({
        texto: nombrar(servicio),
        cambio: { servicio },
      })),
    },
    Grupo: {
      valor: nombrarGrupo(estado.grupo),
      opciones: PERSONAL.map((_, grupo) => ({ texto: nombrarGrupo(grupo), cambio: { grupo } })),
    },
  };
}

/**
 * La lista abierta de un filtro, con una capa transparente que la cierra al hacer clic fuera.
 * @param {object} filtro - la caja del filtro en zonas.json.
 * @param {{valor: string, opciones: object[]}} contenido - de armarOpciones.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado de la capa y la lista.
 */
function armarLista(filtro, { valor, opciones }, estado, pagina) {
  const zona = {
    x: filtro.slicer.x,
    y: filtro.slicer.y + filtro.slicer.h + SEPARACION_LISTA,
    w: Math.max(ANCHO_LISTA, filtro.slicer.w),
    h: opciones.length * ALTO_OPCION + 14,
  };
  const lista = opciones
    .map(
      ({ texto, cambio }) =>
        `<a class="opcion${texto === valor ? " elegido" : ""}" href="${enlace(estado, cambio, pagina)}">${escapar(texto)}</a>`,
    )
    .join("");
  const cierre = `<a class="capa-cierre" href="${enlace(estado, {}, pagina)}" aria-label="Cerrar la lista"></a>`;
  return cierre + caja(zona, lista, "lista-filtro");
}

/**
 * La línea de contexto: qué período se lee y vs qué se compara.
 * @param {number} cierre - AAAAMM.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado.
 */
function armarContexto(cierre, pagina) {
  const ventana = nombrarVentana(cierre);
  const texto =
    pagina === "p1"
      ? `Salidas de ${ventana} vs los 12 meses anteriores.`
      : `Salidas y coberturas de ${ventana}. Plazas y contratos al ${fecharCierre(cierre)}.`;
  return caja(ZONA_CONTEXTO, `<p class="contexto-filtros">${escapar(texto)}</p>`);
}

/**
 * Los filtros de la página y su línea de contexto.
 * @param {object[]} filtros - zonas.json[].filtros de la página.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - de indexarDatos.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado de los campos, del contexto y de la lista abierta.
 */
export function armarFiltros(filtros, estado, datos, pagina) {
  const opciones = armarOpciones(estado, datos);
  const campos = filtros
    .map((filtro) => {
      const clave = PANELES[filtro.etiqueta];
      const href = enlace(estado, { panel: estado.panel === clave ? "" : clave }, pagina);
      return caja(
        filtro.slicer,
        `<a class="campo" href="${href}"><span>${escapar(opciones[filtro.etiqueta].valor)}</span>${FLECHA}</a>`,
      );
    })
    .join("");
  const abierto = filtros.find((filtro) => PANELES[filtro.etiqueta] === estado.panel);
  const lista = abierto ? armarLista(abierto, opciones[abierto.etiqueta], estado, pagina) : "";
  return campos + armarContexto(estado.cierre, pagina) + lista;
}
