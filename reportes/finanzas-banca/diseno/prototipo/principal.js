// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, mes de cierre,
//             leyenda, «¿Cómo leer?», origen, fecha de corte y los botones sobre las pestañas), dibuja la página
//             pedida y abre los overlays.
// Entradas  : prototipo/datos.json, los tokens del nivel estratégico, chrome/salida/zonas.json y los SVG de
//             chrome/salida/svg/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, ?ayuda=leer u
//             ?ayuda=origen, y ?captura=1 para el render sin escala ni barra de navegación. Sin barra
//             también dentro de un marco del mismo origen.

import { FECHA_CORTE, MESES_CORTOS, MES_CIERRE, caja, escapar, leerColores } from "./comun.js";
import { dibujarComoLeer, dibujarOrigen } from "./overlays.js";
import { dibujarTablero } from "./tablero.js";
import { dibujarVarianzas } from "./varianzas.js";

// Los tokens viven en el nivel, no en el reporte: la ruta sube desde reportes/<reporte>/diseno.
const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "../../../diseno/estrategico/tokens.json",
  zonas: "chrome/salida/zonas.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "chrome/salida/svg/p1.svg", dibujar: dibujarTablero },
  p2: { indice: 1, svg: "chrome/salida/svg/p2.svg", dibujar: dibujarVarianzas },
};
const ZONA_PIE_DERECHO = { x: 1372, y: 1046, w: 500, h: 26 };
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
 * La leyenda de la notación en la cabecera oscura: los mismos rellenos, en claro.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la leyenda.
 */
function armarLeyenda(colores) {
  const muestra = (relleno, borde) =>
    `<svg width="14" height="14" aria-hidden="true"><rect x="0.75" y="0.75" width="12.5" height="12.5" fill="${relleno}" stroke="${borde}" stroke-width="1.5"/></svg>`;
  const rayado =
    `<svg width="14" height="14" aria-hidden="true"><defs><pattern id="rayaLeyenda" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
    `<rect width="1.6" height="4" fill="${colores.cabeceraTexto}"/></pattern></defs>` +
    `<rect x="0.75" y="0.75" width="12.5" height="12.5" fill="url(#rayaLeyenda)" stroke="${colores.cabeceraTexto}" stroke-width="1.5"/></svg>`;
  const elementos = [
    [muestra(colores.cabeceraTexto, colores.cabeceraTexto), "AC"],
    [muestra("none", colores.cabeceraTexto), "PL"],
    [muestra(colores.serieSecundaria, colores.serieSecundaria), "PY"],
    [rayado, "FC"],
  ];
  return `<div class="leyenda">${elementos.map(([icono, texto]) => `<span>${icono}${texto}</span>`).join("")}</div>`;
}

/**
 * Los botones de navegación sobre las pestañas del SVG: transparentes, porque la pestaña ya está dibujada. Son los
 * que en Power BI llevan la acción de navegar a la página, con la navegación nativa apagada.
 * @param {object[]} pestanas - zonas.json[].navegacion de la página.
 * @returns {string} un enlace por pestaña.
 */
function armarPestanas(pestanas) {
  return pestanas
    .map((pestana) => {
      const actual = pestana.activa ? ' aria-current="page"' : "";
      return caja(pestana, `<a class="pestana" href="#${pestana.pagina}"${actual}>${escapar(pestana.texto)}</a>`);
    })
    .join("");
}

/**
 * El chrome que pinta el BI encima del SVG: titular, hueco de cabecera, pestañas, botón de ayuda y pie derecho.
 * @param {object} zonas - la página de zonas.json.
 * @param {string} titular - el titular de hallazgo.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, titular, colores) {
  const selector =
    `<label class="selector-mes"><span>Mes de cierre</span>` +
    `<span class="valor-selector">${MESES_CORTOS[MES_CIERRE - 1]} 2026 <span aria-hidden="true">&#9662;</span></span></label>`;
  const hueco = caja(zonas.huecoCabecera, `<div class="hueco">${selector}${armarLeyenda(colores)}</div>`);
  const boton = caja(
    zonas.botonComoLeer,
    `<a class="boton-ayuda" href="?ayuda=leer${location.hash}">${ICONO_AYUDA}<span>¿Cómo leer?</span></a>`,
  );
  const pie = caja(
    ZONA_PIE_DERECHO,
    `<a class="enlace-pie" href="?ayuda=origen${location.hash}">Origen y cifras de control</a><span>Corte al ${FECHA_CORTE}</span>`,
    "pie-derecho",
  );
  return (
    caja(zonas.titular, `<p>${escapar(titular)}</p>`, "titular") +
    hueco +
    armarPestanas(zonas.navegacion ?? []) +
    boton +
    pie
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
  const { titular, contenido } = pagina.dibujar(recursos.datos, recursos.colores);
  const ayuda = parametros.get("ayuda");
  const overlay =
    ayuda === "leer" ? dibujarComoLeer() : ayuda === "origen" ? dibujarOrigen(recursos.datos, recursos.colores) : "";
  const lienzo = document.getElementById("lienzo");
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], titular, recursos.colores) +
    (overlay ? `<div class="velo"></div>${overlay}` : "");
  for (const enlace of lienzo.querySelectorAll("[data-cerrar]")) {
    enlace.setAttribute("href", `?${location.hash}`);
  }
  for (const enlace of document.querySelectorAll(".navegacion a[data-pagina]")) {
    enlace.classList.toggle("activa", enlace.dataset.pagina === clave);
  }
  escalar(lienzo);
}

/**
 * Punto de entrada: lee los archivos, dibuja y vuelve a dibujar al cambiar de página o de tamaño.
 */
async function iniciar() {
  document.body.classList.toggle("captura", parametros.get("captura") === "1");
  // Dentro de una página del mismo origen que lo enmarca, la navegación la da esa página y la barra
  // propia taparía el pie. Con un marco de otro origen, frameElement es null y la barra se queda.
  document.body.classList.toggle("enmarcado", window.frameElement !== null);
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
