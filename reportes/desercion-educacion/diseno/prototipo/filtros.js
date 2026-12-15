// Propósito : pinta los filtros Carrera y Turno en la fila bajo el titular y, si se abrió uno, su lista de opciones. En Power BI son
//             dos segmentadores desplegables sobre la tabla Carrera.
// Entradas  : las zonas de filtro de chrome/salida/zonas.json, el estado y datos.json.
// Salidas   : el marcado de los filtros y del menú abierto, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, iniciarMayuscula, pulsador } from "./comun.js";
import { VIA_FOTO, VIA_RIEL, sumarCarreras, turnosDe } from "./estado.js";

const ANCHO_MENU = { carrera: 340, turno: 200 };
const ALTO_OPCION = 34;
const MARGEN_MENU = 8;

/**
 * Las opciones de un filtro, con el cambio de estado que pide cada una. Cada filtro ofrece solo lo que existe con el
 * otro, como los segmentadores de una misma tabla.
 * @param {string} clave - carrera o turno.
 * @param {object} estado - el estado.
 * @param {object} datos - datos.json.
 * @returns {{texto: string, cambio: object, esActual: boolean}[]} las opciones.
 */
function opciones(clave, estado, datos) {
  if (clave === "turno") {
    const turnos = turnosDe(datos, estado.carrera).map((turno) => ({
      texto: iniciarMayuscula(turno),
      cambio: { turno },
      esActual: turno === estado.turno,
    }));
    return [{ texto: "Todos", cambio: { turno: "" }, esActual: !estado.turno }, ...turnos];
  }
  const carreras = sumarCarreras(datos, estado.turno)
    .map((fila) => fila.Carrera)
    .sort((a, b) => a.localeCompare(b, "es"))
    .map((carrera) => ({
      texto: carrera,
      cambio: { carrera, via: VIA_RIEL },
      esActual: carrera === estado.carrera,
    }));
  return [{ texto: "Todas", cambio: { carrera: "", via: "" }, esActual: !estado.carrera }, ...carreras];
}

/**
 * Los filtros y el menú abierto, con una capa transparente que lo cierra al hacer clic afuera.
 * @param {{etiqueta: string, x: number, y: number, w: number, h: number}[]} zonas - zonas.json[].filtros.
 * @param {object} estado - el estado.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
export function armarFiltros(zonas, estado, datos) {
  const campos = zonas.map((zona) => {
    const clave = zona.etiqueta.toLowerCase();
    const vacio = clave === "carrera" ? "Todas" : "Todos";
    // Lo elegido con una foto no mueve el segmentador: la foto y el filtro son dos selecciones distintas.
    const elegido = clave === "carrera" && estado.via === VIA_FOTO ? "" : estado[clave];
    const cambio = { menu: estado.menu === clave ? "" : clave };
    const campo = `<span>${escapar(iniciarMayuscula(elegido) || vacio)}</span><i class="flecha"></i>`;
    return caja(zona, pulsador(cambio, campo, "campo", Boolean(elegido)));
  });
  const abierta = zonas.find((zona) => zona.etiqueta.toLowerCase() === estado.menu);
  if (!abierta) {
    return campos.join("");
  }
  const lista = opciones(estado.menu, estado, datos);
  const zona = {
    x: abierta.x,
    y: abierta.y + abierta.h + 4,
    w: ANCHO_MENU[estado.menu],
    h: lista.length * ALTO_OPCION + 2 * MARGEN_MENU,
  };
  const marcado = lista.map(({ texto, cambio, esActual }) =>
    pulsador(cambio, `<span class="vigilar">${escapar(texto)}</span>`, "opcion", esActual),
  );
  return `${campos.join("")}${pulsador({}, "", "capa-cierre")}${caja(zona, marcado.join(""), "menu")}`;
}
