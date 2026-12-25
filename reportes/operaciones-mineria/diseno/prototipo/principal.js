// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, contexto, turno, hora de corte y
//             botones), dibuja la página pedida en el corte elegido y abre «¿Cómo leer?».
// Entradas  : prototipo/datos.json, y los tokens y el chrome de propuesta/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, ?corte=8 a ?corte=19, ?ayuda=leer,
//             y ?captura=1 para el render sin escala.

import { caja, escapar, leerColores } from "./comun.js";
import { dibujarEquipos } from "./equipos.js";
import { dibujarAyuda } from "./overlays.js";
import { dibujarTurno } from "./turno.js";

const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "propuesta/tokens.json",
  zonas: "propuesta/chrome/salida/zonas.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "propuesta/chrome/salida/svg/p1.svg", dibujar: dibujarTurno },
  p2: { indice: 1, svg: "propuesta/chrome/salida/svg/p2.svg", dibujar: dibujarEquipos },
};
// Hora de corte con que abre el reporte (spec, sección 6).
const CORTE_POR_DEFECTO = "14:00";
const CONTEXTO = "Toneladas métricas secas vs plan al corte";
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
 * La fila de cortes de la hora pedida en ?corte=, o la de las 14:00.
 * @param {object} datos - datos.json.
 * @returns {object} la fila del corte.
 */
function corteElegido(datos) {
  const pedido = parametros.get("corte");
  const hora = pedido === null ? CORTE_POR_DEFECTO : `${pedido.padStart(2, "0")}:00`;
  const corte = datos.consultas.cortes.find((candidato) => candidato.HoraCorte === hora);
  return corte ?? datos.consultas.cortes.find((candidato) => candidato.HoraCorte === CORTE_POR_DEFECTO);
}

/**
 * Enlace con el corte de ahora y, si se pide, un overlay; por defecto, a la misma página.
 * @param {string} [ayuda] - overlay a abrir: leer.
 * @param {string} [hash] - página de destino, como #p2.
 * @returns {string} el href.
 */
function enlace(ayuda, hash = location.hash) {
  const consulta = new URLSearchParams();
  if (parametros.has("corte")) {
    consulta.set("corte", parametros.get("corte"));
  }
  if (ayuda) {
    consulta.set("ayuda", ayuda);
  }
  return `?${consulta.toString()}${hash}`;
}

/**
 * Los filtros sobre sus casillas: el turno, que en este prototipo es uno solo, y la hora de corte, con un selector
 * transparente encima.
 * @param {object[]} casillas - zonas.json[].filtros de la página.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila del corte.
 * @returns {string} el marcado de los filtros.
 */
function armarFiltros([turno, hora], datos, corte) {
  const opciones = datos.consultas.cortes
    .map(
      (candidato) =>
        `<option value="${Number(candidato.HoraCorte.slice(0, 2))}" ${candidato.IdHora === corte.IdHora ? "selected" : ""}>` +
        `${candidato.HoraCorte}</option>`,
    )
    .join("");
  return (
    caja(turno.slicer, `<span>${escapar(datos.consultas.turno[0].NombreTurno)}</span><i class="flecha"></i>`, "campo") +
    caja(
      hora.slicer,
      `<span class="hora-corte">${corte.HoraCorte}</span><i class="flecha"></i>` +
        `<select id="selectorCorte" aria-label="Hora de corte">${opciones}</select>`,
      "campo",
    )
  );
}

/**
 * El chrome que pinta el BI encima del SVG. La navegación va en enlaces transparentes, porque el riel ya está
 * dibujado: en Power BI llevan la acción de navegar, con la navegación nativa apagada.
 * @param {object} zonas - la página de zonas.json.
 * @param {string} titular - el titular.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila del corte.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, titular, datos, corte) {
  const boton = (clave, destino, texto) =>
    `<a class="boton" href="${destino}"><svg viewBox="0 0 24 24" aria-hidden="true">${TRAZOS[clave]}</svg>${texto}</a>`;
  const paginas = zonas.navegacion.map((zona) =>
    caja(
      zona,
      `<a class="pagina" href="${enlace(undefined, `#${zona.pagina}`)}" aria-label="${escapar(zona.texto)}"` +
        `${zona.activa ? ' aria-current="page"' : ""}></a>`,
    ),
  );
  return (
    caja(zonas.titular, `<h1 class="titular" data-prosa>${escapar(titular)}</h1>`) +
    caja(zonas.corte, `<p class="contexto">${escapar(CONTEXTO)}</p>`) +
    paginas.join("") +
    caja(zonas.botonRestablecer, boton("restablecer", `?${location.hash}`, "Restablecer filtros")) +
    caja(zonas.botonComoLeer, boton("leer", enlace("leer"), "¿Cómo leer?")) +
    armarFiltros(zonas.filtros, datos, corte)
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
 * Dibuja la página del hash actual en el corte elegido, con su chrome y, si se pidió, su overlay.
 * @param {{datos: object, colores: Record<string, string>, zonas: object}} recursos - lo leído al arrancar.
 */
function dibujar(recursos) {
  const clave = location.hash.slice(1) in PAGINAS ? location.hash.slice(1) : "p1";
  const pagina = PAGINAS[clave];
  const corte = corteElegido(recursos.datos);
  const { titular, contenido } = pagina.dibujar(recursos.datos, recursos.colores, corte);
  const overlay =
    parametros.get("ayuda") === "leer"
      ? `<div class="velo"></div>${dibujarAyuda(clave, recursos.datos, recursos.colores)}`
      : "";
  const lienzo = document.getElementById("lienzo");
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], titular, recursos.datos, corte) +
    overlay;
  for (const cerrar of lienzo.querySelectorAll("[data-cerrar]")) {
    cerrar.setAttribute("href", enlace());
  }
  document.getElementById("selectorCorte").addEventListener("change", (evento) => {
    parametros.set("corte", evento.target.value);
    location.search = enlace(parametros.get("ayuda"));
  });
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
