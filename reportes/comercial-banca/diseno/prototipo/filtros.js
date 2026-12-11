// Propósito : pinta los cuatro chips de la fila de filtros (Semana, Zona, Producto y Agencia) con su valor y,
//             si se pidió, el panel del chip con sus opciones. En Power BI cada panel es un bookmark.
// Entradas  : las zonas de filtros de chrome/salida/zonas.json, el estado de la URL y datos.json.
// Salidas   : el marcado de los chips y del panel abierto, en coordenadas del lienzo de 1920x1080.

import { PRODUCTOS, ZONAS, caja, enlace, escapar } from "./comun.js";

const ALTO_OPCION = 30;
const ANCHO_MINIMO_PANEL = 300;
const Y_PANEL = 152;
const FLECHA = '<span class="flecha" aria-hidden="true">&#9662;</span>';

/**
 * El valor que muestra cada chip según el estado.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @returns {Record<string, string>} el texto de cada chip, por etiqueta.
 */
function valoresChips(estado, datos) {
  const semana = datos.consultas.semanas.find((candidata) => candidata.Clave === estado.semana);
  return {
    Semana: semana.AnioIso === 2026 ? semana.Etiqueta : `${semana.Etiqueta}/${semana.AnioIso}`,
    Zona: estado.zona || "Toda la red",
    Producto: estado.producto || "Todos",
    Agencia: estado.agencia || "Todas",
  };
}

/**
 * Una opción de un panel: enlace al estado que deja elegida.
 * @param {string} href - el enlace.
 * @param {string} texto - lo que se lee.
 * @param {boolean} esActual - si es la opción vigente.
 * @param {string} [etiqueta] - marca a la derecha, como «en curso».
 * @returns {string} el marcado de la opción.
 */
function opcion(href, texto, esActual, etiqueta = "") {
  const actual = esActual ? ' aria-current="true"' : "";
  const marca = etiqueta ? `<span class="marca-opcion">${escapar(etiqueta)}</span>` : "";
  return `<a class="opcion${esActual ? " actual" : ""}" href="${href}"${actual}><span>${escapar(texto)}</span>${marca}</a>`;
}

/**
 * La marca de una semana en su panel: en curso, sin año anterior o sin meta.
 * @param {object} semana - fila de semanas.
 * @returns {string} la marca, o cadena vacía.
 */
function marcaSemana(semana) {
  if (semana.EnCurso) {
    return "en curso";
  }
  if (!semana.ConMeta) {
    return "sin meta";
  }
  return semana.ConPy ? "" : "sin año anterior";
}

/**
 * Opciones del panel Semana, de la más reciente a la más antigua.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string[]} las opciones.
 */
function opcionesSemana(estado, datos, pagina) {
  return [...datos.consultas.semanas]
    .sort((a, b) => b.Clave.localeCompare(a.Clave))
    .map((semana) => {
      const texto = semana.AnioIso === 2026 ? semana.Etiqueta : `${semana.Etiqueta}/${semana.AnioIso}`;
      const href = enlace(estado, { semana: semana.Clave }, pagina);
      return opcion(href, texto, semana.Clave === estado.semana, marcaSemana(semana));
    });
}

/**
 * Opciones del panel Zona; elegir una zona quita la agencia.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string[]} las opciones.
 */
function opcionesZona(estado, pagina) {
  const red = opcion(enlace(estado, { zona: "", agencia: "" }, pagina), "Toda la red", !estado.zona);
  return [
    red,
    ...ZONAS.map((zona) => opcion(enlace(estado, { zona, agencia: "" }, pagina), zona, zona === estado.zona)),
  ];
}

/**
 * Opciones del panel Producto.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string[]} las opciones.
 */
function opcionesProducto(estado, pagina) {
  const todos = opcion(enlace(estado, { producto: "" }, pagina), "Todos", !estado.producto);
  return [
    todos,
    ...PRODUCTOS.map((producto) =>
      opcion(enlace(estado, { producto }, pagina), producto, producto === estado.producto),
    ),
  ];
}

/**
 * Opciones del panel Agencia: las agencias de la zona elegida, o las zonas para elegir una antes. Elegir una
 * agencia lleva a la página 2, donde están sus ejecutivos.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string[]} las opciones.
 */
function opcionesAgencia(estado, datos, pagina) {
  if (!estado.zona) {
    const total = datos.consultas.agencias.filter((agencia) => agencia.Clave === estado.semana).length;
    const aviso = `<p class="nota-panel">Elige primero una zona: la red tiene ${total} agencias.</p>`;
    return [aviso, ...ZONAS.map((zona) => opcion(enlace(estado, { zona, panel: "agencia" }, pagina), zona, false))];
  }
  const agencias = datos.consultas.agencias
    .filter((agencia) => agencia.Clave === estado.semana && agencia.Zona === estado.zona)
    .map((agencia) => agencia.CodigoAgencia)
    .sort();
  const todas = opcion(enlace(estado, { agencia: "" }, pagina), `Todas las de ${estado.zona}`, !estado.agencia);
  return [
    todas,
    ...agencias.map((codigo) => opcion(enlace(estado, { agencia: codigo }, "p2"), codigo, codigo === estado.agencia)),
  ];
}

/**
 * El panel abierto de un chip, debajo de él, con una capa transparente que lo cierra al hacer clic afuera.
 * @param {object} filtro - zona del chip en zonas.json.
 * @param {string[]} opciones - el marcado de cada opción.
 * @param {object} estado - estado de la URL.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado del panel.
 */
function armarPanel(filtro, opciones, estado, pagina) {
  const cerrar = enlace(estado, {}, pagina);
  const alto = opciones.length * ALTO_OPCION + 56;
  const zona = { x: filtro.x, y: Y_PANEL, w: Math.max(filtro.w, ANCHO_MINIMO_PANEL), h: alto };
  const cabeza = `<div class="cabeza-panel"><span>${escapar(filtro.etiqueta)}</span><a class="cerrar" href="${cerrar}">Cerrar</a></div>`;
  return (
    `<a class="capa-cierre" href="${cerrar}" aria-label="Cerrar el panel"></a>` +
    caja(zona, `${cabeza}<div class="opciones">${opciones.join("")}</div>`, "panel-filtro")
  );
}

/**
 * Los chips de la fila de filtros y el panel abierto, si lo hay.
 * @param {object[]} filtros - zonas.json[].filtros de la página.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado de los chips y del panel.
 */
export function armarFiltros(filtros, estado, datos, pagina) {
  const valores = valoresChips(estado, datos);
  const chips = filtros
    .map((filtro) => {
      const clave = filtro.etiqueta.toLowerCase();
      const esElegido = clave === "semana" || Boolean(estado[clave]);
      const href = enlace(estado, { panel: estado.panel === clave ? "" : clave }, pagina);
      const contenido =
        `<a class="chip${esElegido ? " elegido" : ""}" href="${href}" style="padding-left:${filtro.slicer.x - filtro.x}px">` +
        `<span class="valor-chip">${escapar(valores[filtro.etiqueta])}</span>${FLECHA}</a>`;
      return caja(filtro, contenido);
    })
    .join("");
  const opcionesPorPanel = {
    semana: () => opcionesSemana(estado, datos, pagina),
    zona: () => opcionesZona(estado, pagina),
    producto: () => opcionesProducto(estado, pagina),
    agencia: () => opcionesAgencia(estado, datos, pagina),
  };
  const filtroAbierto = filtros.find((filtro) => filtro.etiqueta.toLowerCase() === estado.panel);
  const panel = filtroAbierto ? armarPanel(filtroAbierto, opcionesPorPanel[estado.panel](), estado, pagina) : "";
  return chips + panel;
}
