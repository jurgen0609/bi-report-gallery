// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular, turno y hora de corte, «¿Cómo
//             leer?», origen, pie y los botones sobre las pestañas), dibuja la página pedida en el corte elegido y abre
//             los overlays.
// Entradas  : prototipo/datos.json, los tokens del nivel operativo, chrome/salida/zonas.json y los SVG de
//             chrome/salida/svg/.
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, ?corte=8 a ?corte=19,
//             ?ayuda=leer u ?ayuda=origen, y ?captura=1 para el render sin escala ni barra de navegación. Sin barra
//             también dentro de un marco del mismo origen.

import { caja, escapar, leerColores } from "./comun.js";
import { dibujarEquipos } from "./equipos.js";
import { dibujarComoLeer, dibujarOrigen } from "./overlays.js";
import { dibujarTurno } from "./turno.js";

// Los tokens viven en el nivel, no en el reporte: la ruta sube desde reportes/<reporte>/diseno.
const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "../../../diseno/operativo/tokens.json",
  zonas: "chrome/salida/zonas.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "chrome/salida/svg/p1.svg", dibujar: dibujarTurno },
  p2: { indice: 1, svg: "chrome/salida/svg/p2.svg", dibujar: dibujarEquipos },
};
// Hora de corte con que abre el reporte (spec, sección 6).
const CORTE_POR_DEFECTO = "14:00";
const ZONA_PIE_DERECHO = { x: 1272, y: 1046, w: 600, h: 26 };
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
 * @param {string} [ayuda] - overlay a abrir: leer u origen.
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
 * Los botones de navegación sobre las pestañas del SVG: transparentes, porque la pestaña ya está dibujada. Son los
 * que en Power BI llevan la acción de navegar a la página, con la navegación nativa apagada.
 * @param {object[]} pestanas - zonas.json[].navegacion de la página.
 * @returns {string} un enlace por pestaña.
 */
function armarPestanas(pestanas) {
  return pestanas
    .map((pestana) => {
      const actual = pestana.activa ? ' aria-current="page"' : "";
      const vinculo = `<a class="pestana" href="${enlace(undefined, `#${pestana.pagina}`)}"${actual}>${escapar(pestana.texto)}</a>`;
      return caja(pestana, vinculo);
    })
    .join("");
}

/**
 * Turno y hora de corte en el hueco de la cabecera; un selector transparente cambia el corte.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila del corte.
 * @returns {string} el marcado del bloque.
 */
function armarCorte(datos, corte) {
  const opciones = datos.consultas.cortes
    .map(
      (candidato) =>
        `<option value="${Number(candidato.HoraCorte.slice(0, 2))}" ${candidato.IdHora === corte.IdHora ? "selected" : ""}>` +
        `${candidato.HoraCorte}</option>`,
    )
    .join("");
  return (
    `<div class="corte"><div class="dato-corte"><span class="rotulo-corte">Turno</span>` +
    `<span class="valor-turno">${escapar(datos.consultas.turno[0].NombreTurno)}</span></div>` +
    `<label class="dato-corte selector-corte"><span class="rotulo-corte">Corte</span>` +
    `<span class="valor-corte">${corte.HoraCorte}<span class="flecha" aria-hidden="true">&#9662;</span></span>` +
    `<select id="selectorCorte" aria-label="Hora de corte">${opciones}</select></label></div>`
  );
}

/**
 * El chrome que pinta el BI encima del SVG: titular, turno y corte, botón de ayuda y pie derecho.
 * @param {object} zonas - la página de zonas.json.
 * @param {string} titular - el titular de hallazgo.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila del corte.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, titular, datos, corte) {
  const boton = caja(
    zonas.botonComoLeer,
    `<a class="boton-ayuda" href="${enlace("leer")}">${ICONO_AYUDA}<span>¿Cómo leer?</span></a>`,
  );
  const pie = caja(
    ZONA_PIE_DERECHO,
    `<a class="enlace-pie" href="${enlace("origen")}">Origen y cifras de control</a>` +
      `<span>Turno ${escapar(datos.consultas.turno[0].NombreTurno)}, corte de las ${corte.HoraCorte}</span>`,
    "pie-derecho",
  );
  return (
    caja(zonas.titular, `<p>${escapar(titular)}</p>`, "titular") +
    caja(zonas.corte, armarCorte(datos, corte)) +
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
 * Overlay pedido en ?ayuda=, o ninguno.
 * @param {{datos: object, colores: Record<string, string>}} recursos - lo leído al arrancar.
 * @returns {string} el marcado del overlay con su velo, o vacío.
 */
function armarOverlay(recursos) {
  const ayuda = parametros.get("ayuda");
  const dibujos = { leer: dibujarComoLeer, origen: dibujarOrigen };
  return ayuda in dibujos ? `<div class="velo"></div>${dibujos[ayuda](recursos.datos, recursos.colores)}` : "";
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
  const lienzo = document.getElementById("lienzo");
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], titular, recursos.datos, corte) +
    armarOverlay(recursos);
  for (const cerrar of lienzo.querySelectorAll("[data-cerrar]")) {
    cerrar.setAttribute("href", enlace());
  }
  document.getElementById("selectorCorte").addEventListener("change", (evento) => {
    parametros.set("corte", evento.target.value);
    location.search = enlace(parametros.get("ayuda"));
  });
  for (const vinculo of document.querySelectorAll(".navegacion a[data-pagina]")) {
    vinculo.classList.toggle("activa", vinculo.dataset.pagina === clave);
  }
  for (const vinculo of document.querySelectorAll(".navegacion a[data-ayuda]")) {
    vinculo.setAttribute("href", enlace(vinculo.dataset.ayuda));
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
