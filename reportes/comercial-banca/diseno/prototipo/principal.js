// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, chips con su panel,
//             leyenda, «¿Cómo leer?», origen, fecha de corte y los botones sobre las pestañas), dibuja la página
//             pedida con los filtros de la URL y abre los overlays.
// Entradas  : prototipo/datos.json, los tokens del nivel táctico, chrome/salida/zonas.json y los SVG de
//             chrome/salida/svg/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, los filtros
//             ?semana=&zona=&producto=&agencia=, ?panel= con el panel de un chip abierto, ?ayuda=leer u
//             ?ayuda=origen, y ?captura=1 para el render sin escala.

import { FECHA_CORTE, caja, enlace, escapar, leerColores, leerEstado } from "./comun.js";
import { armarFiltros } from "./filtros.js";
import { dibujarMetas } from "./metas.js";
import { dibujarComoLeer, dibujarOrigen } from "./overlays.js";
import { dibujarTendenciaEquipo } from "./tendencia.js";

// Los tokens viven en el nivel, no en el reporte: la ruta sube desde reportes/<reporte>/diseno.
const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "../../../diseno/tactico/tokens.json",
  zonas: "chrome/salida/zonas.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "chrome/salida/svg/p1.svg", dibujar: dibujarMetas },
  p2: { indice: 1, svg: "chrome/salida/svg/p2.svg", dibujar: dibujarTendenciaEquipo },
};
const ZONA_LEYENDA = { x: 1180, y: 106, w: 716, h: 40 };
const ZONA_PIE_DERECHO = { x: 1372, y: 1046, w: 524, h: 26 };
const ICONO_AYUDA =
  '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="none" stroke="#FFFFFF" stroke-width="1.5"/><path d="M8 7v5M8 4v1.5" stroke="#FFFFFF" stroke-width="1.8"/></svg>';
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
 * La leyenda de la notación, a la derecha de la fila de filtros.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la leyenda.
 */
function armarLeyenda(colores) {
  const muestra = (relleno, borde) =>
    `<svg width="16" height="16" aria-hidden="true"><rect x="0.75" y="0.75" width="14.5" height="14.5" fill="${relleno}" stroke="${borde}" stroke-width="1.5"/></svg>`;
  const raya = `<svg width="20" height="16" aria-hidden="true"><line x1="0" y1="8" x2="20" y2="8" stroke="${colores.serieSecundaria}" stroke-width="3"/></svg>`;
  const rayado =
    `<svg width="16" height="16" aria-hidden="true"><defs><pattern id="rayaLeyenda" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
    `<rect width="2" height="5" fill="${colores.principal}"/></pattern></defs>` +
    `<rect x="0.75" y="0.75" width="14.5" height="14.5" fill="url(#rayaLeyenda)" stroke="${colores.principal}" stroke-width="1.5"/></svg>`;
  const elementos = [
    [muestra(colores.principal, colores.principal), "Real"],
    [muestra("none", colores.tinta), "Meta"],
    [raya, "Año anterior"],
    [rayado, "Semana en curso"],
  ];
  return `<div class="leyenda">${elementos.map(([icono, texto]) => `<span>${icono}${texto}</span>`).join("")}</div>`;
}

/**
 * Los botones de navegación sobre las pestañas del SVG: transparentes, porque la pestaña ya está dibujada. Son los
 * que en Power BI llevan la acción de navegar a la página, con la navegación nativa apagada. Conservan los filtros.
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
 * El chrome que pinta el BI encima del SVG: titular, chips, leyenda, pestañas, botón de ayuda y pie derecho.
 * @param {object} zonas - la página de zonas.json.
 * @param {{titular: string, estado: object, datos: object, colores: Record<string, string>, clave: string}} contexto -
 *   lo que necesita el chrome.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, { titular, estado, datos, colores, clave }) {
  const boton = caja(
    zonas.botonComoLeer,
    `<a class="boton-ayuda" href="${enlace(estado, { ayuda: "leer" }, clave)}">${ICONO_AYUDA}<span>¿Cómo leer?</span></a>`,
  );
  const pie = caja(
    ZONA_PIE_DERECHO,
    `<a class="enlace-pie" href="${enlace(estado, { ayuda: "origen" }, clave)}">Origen y cifras de control</a><span>Corte al ${FECHA_CORTE}</span>`,
    "pie-derecho",
  );
  return (
    caja(zonas.titular, `<p>${escapar(titular)}</p>`, "titular") +
    caja(ZONA_LEYENDA, armarLeyenda(colores)) +
    armarPestanas(zonas.navegacion ?? [], estado) +
    boton +
    pie +
    armarFiltros(zonas.filtros, estado, datos, clave)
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
  const contexto = { titular, estado, datos: recursos.datos, colores: recursos.colores, clave };
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], contexto) +
    (overlay ? `<div class="velo"></div>${overlay}` : "");
  for (const cerrar of lienzo.querySelectorAll("[data-cerrar]")) {
    cerrar.setAttribute("href", enlace(estado, {}, clave));
  }
  escalar(lienzo);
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
