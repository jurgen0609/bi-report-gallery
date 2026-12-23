// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, contexto, filtros y botones),
//             dibuja la página pedida con lo elegido, aplica cada clic y abre los overlays.
// Entradas  : prototipo/datos.json, fotos/, y los tokens y el chrome de diseno/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, y el estado inicial en la URL:
//             ?carrera=<nombre>&via=foto|riel, ?turno=diurno|nocturno, ?tema=ambos|estudios|pagos, ?menu=carrera|turno,
//             ?ayuda=leer. ?captura=1 quita la escala, para el render, y ?revision=1 pinta los textos que no
//             entran en su caja.

import { caja, escapar, leerColores, leerFotos, pulsador } from "./comun.js";
import { SIN_FILTROS, cambiarEstado, leerEstado } from "./estado.js";
import { armarFiltros } from "./filtros.js";
import { dibujarLista } from "./lista.js";
import { dibujarModelo } from "./modelo.js";
import { dibujarAyuda } from "./overlays.js";

const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "tokens.json",
  zonas: "chrome/salida/zonas.json",
  manifiesto: "fotos/fotos.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "chrome/salida/svg/p1.svg", dibujar: dibujarLista },
  p2: { indice: 1, svg: "chrome/salida/svg/p2.svg", dibujar: dibujarModelo },
};
const TRAZOS = {
  restablecer: '<path d="M3 4h18l-7 8.5V19l-4 2v-8.5L3 4z"/><path d="M16 15l5 5M21 15l-5 5"/>',
  leer: '<circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.4 2.4c-.6.3-1 .8-1 1.5v.6"/><path d="M12 17h.01"/>',
};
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
 * El chrome que pinta el BI encima del SVG. La navegación va en botones transparentes, porque el riel ya está
 * dibujado: en Power BI llevan la acción de navegar, con la navegación nativa apagada.
 * @param {object} zonas - la página de zonas.json.
 * @param {{titular: string, contexto: string}} textos - el titular y la línea de contexto de la página.
 * @param {object} estado - el estado.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, { titular, contexto }, estado, datos) {
  const icono = (clave) => `<svg viewBox="0 0 24 24" aria-hidden="true">${TRAZOS[clave]}</svg>`;
  const paginas = zonas.navegacion.map((zona) =>
    caja(
      zona,
      `<a class="pagina" href="#${zona.pagina}" aria-label="${escapar(zona.texto)}"${zona.activa ? ' aria-current="page"' : ""}></a>`,
    ),
  );
  return (
    caja(zonas.titular, `<h1 class="titular vigilar" data-prosa>${escapar(titular)}</h1>`) +
    caja(zonas.corte, `<p class="corte vigilar">${escapar(contexto)}</p>`) +
    paginas.join("") +
    // Sin filtros en la página no hay nada que restablecer.
    (zonas.filtros.length
      ? caja(zonas.botonRestablecer, pulsador(SIN_FILTROS, `${icono("restablecer")}Restablecer filtros`, "boton"))
      : "") +
    caja(zonas.botonComoLeer, pulsador({ ayuda: "leer" }, `${icono("leer")}¿Cómo leer?`, "boton")) +
    armarFiltros(zonas.filtros, estado, datos)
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
 * Anota en el body los textos que no entran en su caja y, con ?revision=1, los pinta sobre el lienzo.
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
  if (parametros.get("revision") === "1") {
    lienzo.insertAdjacentHTML(
      "beforeend",
      `<div class="revision">Textos cortados: ${cortados.length}<br>${cortados.map(escapar).join("<br>")}</div>`,
    );
  }
}

/**
 * Dibuja la página del hash actual con su chrome y, si se pidió, su overlay.
 * @param {object} recursos - lo leído al arrancar.
 * @param {object} estado - el estado.
 */
function dibujar(recursos, estado) {
  const clave = location.hash.slice(1) in PAGINAS ? location.hash.slice(1) : "p1";
  const pagina = PAGINAS[clave];
  const { contenido, ...textos } = pagina.dibujar(recursos.datos, estado, recursos);
  const overlay = estado.ayuda ? pulsador({}, "", "velo") + dibujarAyuda(clave, recursos.creditos) : "";
  const lienzo = document.getElementById("lienzo");
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], textos, estado, recursos.datos) +
    overlay;
  escalar(lienzo);
  marcarCortados(lienzo);
}

/**
 * Lee los archivos del reporte.
 * @returns {Promise<object>} datos, zonas, colores, fotos y créditos.
 */
async function cargar() {
  const [datos, tokens, zonas, manifiesto] = await Promise.all(Object.values(ARCHIVOS).map(leerJson));
  return { datos, zonas, fotos: leerFotos(manifiesto), colores: leerColores(tokens), creditos: manifiesto.fotos };
}

/**
 * Punto de entrada: carga, dibuja y vuelve a dibujar con cada clic, cambio de página o de tamaño.
 */
async function iniciar() {
  document.body.classList.toggle("captura", parametros.get("captura") === "1");
  const lienzo = document.getElementById("lienzo");
  try {
    const recursos = await cargar();
    // La hoja de estilos toma los colores de los tokens: ningún color se repite en el HTML.
    for (const [rol, color] of Object.entries(recursos.colores)) {
      document.documentElement.style.setProperty(`--${rol}`, color);
    }
    let estado = leerEstado(parametros, recursos.datos);
    dibujar(recursos, estado);
    lienzo.addEventListener("click", (evento) => {
      const pulsado = evento.target.closest("[data-cambio]");
      if (pulsado) {
        estado = cambiarEstado(estado, JSON.parse(pulsado.dataset.cambio), recursos.datos);
        dibujar(recursos, estado);
      }
    });
    window.addEventListener("hashchange", () => {
      estado = cambiarEstado(estado, {}, recursos.datos);
      dibujar(recursos, estado);
    });
    window.addEventListener("resize", () => escalar(lienzo));
  } catch (error) {
    lienzo.innerHTML = `<p class="error-carga">${escapar(error.message)}</p>`;
    throw error;
  }
}

iniciar();
