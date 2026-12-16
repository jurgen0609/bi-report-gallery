// Propósito : arma el prototipo: pone sobre el chrome SVG lo que pinta el BI (titular y bajada, los 4 filtros del
//             riel con su lista, «Restablecer filtros», «¿Cómo leer?», el enlace al origen, la fecha de corte y un
//             enlace sobre cada página del riel), dibuja la página pedida con los filtros de la URL y abre los
//             overlays.
// Entradas  : prototipo/datos.json, fotos/fotos.json, los tokens compuestos y el chrome de propuesta/ (zonas.json y
//             los SVG de cada página).
// Salidas   : la página en un lienzo de 1920x1080 escalado a la ventana; #p1 y #p2, los filtros
//             ?anio=&mes=&zona=&agencia=&producto=&tprod=, ?panel= con la lista de un filtro abierta, ?ayuda=leer u
//             ?ayuda=origen, y ?captura=1 para el render sin escala.

import { FECHA_CORTE, caja, enlace, escapar, leerColores, leerEstado } from "./comun.js";
import { armarFiltros } from "./filtros.js";
import { dibujarMetas } from "./metas.js";
import { dibujarComoLeer, dibujarOrigen } from "./overlays.js";
import { dibujarTendenciaEquipo } from "./tendencia.js";

// El diseño firmado vive en propuesta/ hasta la reconstrucción: el PBIP sigue con el chrome vigente.
const ARCHIVOS = {
  datos: "prototipo/datos.json",
  tokens: "propuesta/tokens.json",
  zonas: "propuesta/chrome/salida/zonas.json",
  fotos: "fotos/fotos.json",
};
const LIENZO = { ancho: 1920, alto: 1080 };
const PAGINAS = {
  p1: { indice: 0, svg: "propuesta/chrome/salida/svg/p1.svg", dibujar: dibujarMetas },
  p2: { indice: 1, svg: "propuesta/chrome/salida/svg/p2.svg", dibujar: dibujarTendenciaEquipo },
};
const ZONA_ORIGEN = { x: 272, y: 1046, w: 260, h: 28 };
const ZONA_CORTE = { x: 1636, y: 1046, w: 260, h: 28 };
const ICONO_AYUDA =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.4 2.4c-.6.3-1 .8-1 1.5v.6"/><path d="M12 17h.01"/></svg>';
const ICONO_RESTABLECER =
  '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h18l-7 8.5V19l-4 2v-8.5L3 4z"/><path d="M16 15l5 5M21 15l-5 5"/></svg>';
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
 * Un enlace transparente sobre cada página del riel: en Power BI, el botón que navega con la nativa apagada.
 * Conserva los filtros.
 * @param {object[]} paginas - zonas.json[].navegacion de la página.
 * @param {object} estado - estado de la URL.
 * @returns {string} un enlace por página.
 */
function armarNavegacion(paginas, estado) {
  return paginas
    .map((pagina) => {
      const actual = pagina.activa ? ' aria-current="page"' : "";
      return caja(
        pagina,
        `<a class="pagina" href="${enlace(estado, {}, pagina.pagina)}"${actual} aria-label="${escapar(pagina.texto)}"></a>`,
      );
    })
    .join("");
}

/**
 * El chrome que pinta el BI encima del SVG.
 * @param {object} zonas - la página de zonas.json.
 * @param {{titular: string, bajada: string, estado: object, datos: object, clave: string}} contexto - lo que
 *   necesita el chrome.
 * @returns {string} el marcado del chrome.
 */
function armarChrome(zonas, { titular, bajada, estado, datos, clave }) {
  const restablecer = caja(
    zonas.botonRestablecer,
    `<a class="boton contorno" href="?#${clave}">${ICONO_RESTABLECER}Restablecer filtros</a>`,
  );
  const ayuda = caja(
    zonas.botonComoLeer,
    `<a class="boton lleno${estado.ayuda === "leer" ? " activo" : ""}" href="${enlace(estado, { ayuda: "leer" }, clave)}">${ICONO_AYUDA}¿Cómo leer?</a>`,
  );
  return (
    caja(
      zonas.titular,
      `<h1 class="titular" data-prosa>${escapar(titular)}</h1><p class="bajada" data-prosa>${escapar(bajada)}</p>`,
      "",
      'data-bloque="titular"',
    ) +
    restablecer +
    ayuda +
    caja(
      ZONA_ORIGEN,
      `<a class="enlace" href="${enlace(estado, { ayuda: "origen" }, clave)}">Origen y cifras de control</a>`,
    ) +
    caja(ZONA_CORTE, `<span class="etq">Datos al ${FECHA_CORTE}</span>`, "der") +
    armarNavegacion(zonas.navegacion ?? [], estado) +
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
 * @param {{datos: object, colores: Record<string, string>, zonas: object, fotos: object}} recursos - lo leído al
 *   arrancar.
 */
function dibujar(recursos) {
  const clave = location.hash.slice(1) in PAGINAS ? location.hash.slice(1) : "p1";
  const pagina = PAGINAS[clave];
  const estado = leerEstado(parametros, recursos.datos);
  const { titular, bajada, contenido } = pagina.dibujar(recursos.datos, estado, recursos.colores);
  let overlay = "";
  if (estado.ayuda === "leer") {
    overlay = dibujarComoLeer(clave);
  } else if (estado.ayuda === "origen") {
    overlay = dibujarOrigen(recursos.datos, recursos.fotos);
  }
  const lienzo = document.getElementById("lienzo");
  const contexto = { titular, bajada, estado, datos: recursos.datos, clave };
  lienzo.innerHTML =
    `<img class="fondo" src="${pagina.svg}" alt="">` +
    contenido +
    armarChrome(recursos.zonas.paginas[pagina.indice], contexto) +
    (overlay ? `<a class="velo" href="${enlace(estado, {}, clave)}" aria-label="Cerrar"></a>${overlay}` : "");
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
    const [datos, tokens, zonas, fotos] = await Promise.all(Object.values(ARCHIVOS).map(leerJson));
    const recursos = { datos, colores: leerColores(tokens), zonas, fotos };
    // La hoja de estilos toma los colores, el radio y la sombra de los tokens: ningún color se repite en el HTML.
    const raiz = document.documentElement.style;
    for (const [rol, color] of Object.entries(recursos.colores)) {
      raiz.setProperty(`--${rol}`, color);
    }
    const elevacion = tokens.elevacion;
    const medida = (token) => `${token.$value.value}${token.$value.unit}`;
    raiz.setProperty("--radio", medida(tokens.dimension.radio));
    raiz.setProperty(
      "--sombra",
      `${medida(elevacion.desplazamientoX)} ${medida(elevacion.desplazamientoY)} ${medida(elevacion.desenfoque)} ${medida(elevacion.extension)} ${elevacion.color.$value}`,
    );
    dibujar(recursos);
    window.addEventListener("hashchange", () => dibujar(recursos));
    window.addEventListener("resize", () => escalar(document.getElementById("lienzo")));
  } catch (error) {
    document.getElementById("lienzo").innerHTML = `<p class="error-carga">${escapar(error.message)}</p>`;
    throw error;
  }
}

iniciar();
