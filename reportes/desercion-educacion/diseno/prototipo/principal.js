// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, chip Carrera con su panel,
//             corte y cohorte, «¿Cómo leer?», origen y los botones sobre las pestañas), dibuja la página pedida con
//             el filtro de la URL y abre los overlays.
// Entradas  : prototipo/datos.json, los tokens del nivel operativo, chrome/salida/zonas.json y los SVG de
//             chrome/salida/svg/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, ?carrera=<código> o
//             ?turno=diurno|nocturno, ?panel=carrera, ?ayuda=leer u ?ayuda=origen, y ?captura=1 para el render
//             sin escala, que además marca en body[data-cortados] los textos que no entran.

import { caja, enlace, escapar, formatear, leerColores, leerEstado } from "./comun.js";
import { armarChipCarrera } from "./filtros.js";
import { dibujarLista } from "./lista.js";
import { dibujarModelo } from "./modelo.js";
import { dibujarComoLeer, dibujarOrigen } from "./overlays.js";

// Los tokens viven en el nivel, no en el reporte: la ruta sube desde reportes/<reporte>/diseno.
const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "../../../diseno/operativo/tokens.json",
  zonas: "chrome/salida/zonas.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
// La página 2 mide al modelo en toda la cohorte: no lleva el chip Carrera.
const PAGINAS = {
  p1: { indice: 0, svg: "chrome/salida/svg/p1.svg", dibujar: dibujarLista, conChip: true },
  p2: { indice: 1, svg: "chrome/salida/svg/p2.svg", dibujar: dibujarModelo, conChip: false },
};
const ZONA_PIE_DERECHO = { x: 1440, y: 1046, w: 432, h: 26 };
const CORTE = "Cierre del 1er semestre";
const ICONO_AYUDA =
  '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 7v5M8 4v1.5" stroke="currentColor" stroke-width="1.8"/></svg>';
const parametros = new URLSearchParams(location.search);

/**
 * Lee un archivo JSON relativo a la página.
 * @param {string} ruta - ruta relativa.
 * @returns {Promise<object>} el contenido.
 * @throws {Error} si la respuesta no es correcta.
 */
async function leerJson(ruta) {
  const respuesta = await fetch(ruta);
  if (!respuesta.ok) {
    throw new Error(`No se pudo leer ${ruta}: código ${respuesta.status}`);
  }
  return respuesta.json();
}

/**
 * Los botones de navegación sobre las pestañas del SVG: transparentes, porque la pestaña ya está dibujada. Son los
 * que en Power BI llevan la acción de navegar a la página, con la navegación nativa apagada. Conservan el filtro.
 * @param {object[]} pestanas - zonas.json[].navegacion de la página.
 * @param {object} estado - estado de la URL.
 * @returns {string} un enlace por pestaña.
 */
function armarPestanas(pestanas, estado) {
  return pestanas
    .map((pestana) => {
      const actual = pestana.activa ? ' aria-current="page"' : "";
      const href = enlace(estado, {}, pestana.pagina);
      return caja(pestana, `<a class="pestana" href="${href}"${actual}>${escapar(pestana.texto)}</a>`);
    })
    .join("");
}

/**
 * Corte y cohorte en la zona del corte de la cabecera (decisión 3 de la parada 1: el corte va solo aquí).
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
function armarCorte(datos) {
  const resumen = datos.consultas.resumen[0];
  return (
    `<div class="corte"><div class="dato-corte"><span class="rotulo-corte">Corte</span>` +
    `<span class="valor-corte">${CORTE}</span></div>` +
    `<div class="dato-corte"><span class="rotulo-corte">Cohorte de prueba</span>` +
    `<span class="valor-corte">${formatear(resumen.Alumnos, 0)} alumnos</span></div></div>`
  );
}

/**
 * El chrome que pinta el BI encima del SVG: titular, chip, corte, pestañas, botón de ayuda y pie derecho.
 * @param {object} zonas - la página de zonas.json.
 * @param {{titular: string, estado: object, datos: object, clave: string}} contexto - lo que necesita el chrome.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, { titular, estado, datos, clave }) {
  const boton = caja(
    zonas.botonComoLeer,
    `<a class="boton-ayuda" href="${enlace(estado, { ayuda: "leer" }, clave)}">${ICONO_AYUDA}<span>¿Cómo leer?</span></a>`,
  );
  const pie = caja(
    ZONA_PIE_DERECHO,
    `<a class="enlace-pie" href="${enlace(estado, { ayuda: "origen" }, clave)}">Origen y cifras de control</a><span>Corte: ${CORTE}</span>`,
    "pie-derecho",
  );
  const chip = PAGINAS[clave].conChip ? armarChipCarrera(zonas.huecoCabecera, estado, datos, clave) : "";
  return (
    caja(zonas.titular, `<p class="vigilar">${escapar(titular)}</p>`, "titular") +
    caja(zonas.corte, armarCorte(datos)) +
    armarPestanas(zonas.navegacion ?? [], estado) +
    boton +
    pie +
    chip
  );
}

/**
 * Escala el lienzo a la ventana, salvo en modo captura.
 * @param {HTMLElement} lienzo - el contenedor de 1920x1080.
 */
function escalar(lienzo) {
  const escala =
    parametros.get("captura") === "1"
      ? 1
      : Math.min(window.innerWidth / LIENZO.ancho, window.innerHeight / LIENZO.alto);
  lienzo.style.transform = `scale(${escala})`;
}

/**
 * Marca en el body los textos vigilados que no entran en su caja, para la revisión headless.
 * @param {HTMLElement} lienzo - el contenedor de 1920x1080.
 */
function marcarCortados(lienzo) {
  const cortados = [...lienzo.querySelectorAll(".vigilar, .panel, .overlay")]
    .filter(
      (elemento) =>
        elemento.scrollWidth > elemento.clientWidth + 1 || elemento.scrollHeight > elemento.clientHeight + 1,
    )
    .map((elemento) => elemento.textContent.slice(0, 60));
  document.body.dataset.cortados = JSON.stringify(cortados);
  // Con ?revision=1 la lista se pinta sobre el lienzo, porque la captura headless no devuelve el DOM.
  if (parametros.get("revision") === "1") {
    lienzo.insertAdjacentHTML(
      "beforeend",
      `<div class="revision">Textos cortados: ${cortados.length}<br>${cortados.map(escapar).join("<br>")}</div>`,
    );
  }
}

/**
 * Dibuja la página del hash actual con su chrome y, si se pidió, su overlay.
 * @param {{datos: object, colores: Record<string, string>, zonas: object}} recursos - lo leído al arrancar.
 */
function dibujar(recursos) {
  const clave = location.hash.slice(1) in PAGINAS ? location.hash.slice(1) : "p1";
  const pagina = PAGINAS[clave];
  const estado = leerEstado(parametros, recursos.datos);
  const { titular, contenido } = pagina.dibujar(recursos.datos, estado, recursos.colores);
  const overlay =
    estado.ayuda === "leer"
      ? dibujarComoLeer()
      : estado.ayuda === "origen"
        ? dibujarOrigen(recursos.datos, recursos.colores)
        : "";
  const lienzo = document.getElementById("lienzo");
  const contexto = { titular, estado, datos: recursos.datos, clave };
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], contexto) +
    (overlay ? `<div class="velo"></div>${overlay}` : "");
  for (const cerrar of lienzo.querySelectorAll("[data-cerrar]")) {
    cerrar.setAttribute("href", enlace(estado, {}, clave));
  }
  escalar(lienzo);
  marcarCortados(lienzo);
}

/**
 * Punto de entrada: lee los archivos, dibuja y vuelve a dibujar al cambiar de página o de tamaño.
 */
async function iniciar() {
  document.body.classList.toggle("captura", parametros.get("captura") === "1");
  try {
    const [datos, tokens, zonas] = await Promise.all(Object.values(ARCHIVOS).map(leerJson));
    const recursos = { datos, colores: leerColores(tokens), zonas };
    // La hoja de estilos toma los colores de los tokens: ningún color se repite en el HTML.
    for (const [rol, color] of Object.entries(recursos.colores)) {
      document.documentElement.style.setProperty(`--${rol}`, color);
    }
    dibujar(recursos);
    window.addEventListener("hashchange", () => dibujar(recursos));
    window.addEventListener("resize", () => escalar(document.getElementById("lienzo")));
  } catch (error) {
    document.getElementById("lienzo").innerHTML = `<p class="error-carga">${escapar(error.message)}</p>`;
    throw error;
  }
}

iniciar();
