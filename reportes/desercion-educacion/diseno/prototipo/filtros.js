// Propósito : pinta el chip Carrera en el hueco de la cabecera y, si se pidió, su panel agrupado por turno (D14):
//             se elige toda la cohorte, un turno o una carrera. En Power BI el panel es un bookmark.
// Entradas  : la zona huecoCabecera de chrome/salida/zonas.json, el estado de la URL y datos.json.
// Salidas   : el marcado del chip y del panel abierto, en coordenadas del lienzo de 1920x1080.

import { TURNOS, caja, enlace, escapar, formatear, nombreFiltro } from "./comun.js";

const ALTO_OPCION = 30;
const ALTO_CABEZA_PANEL = 56;
const ANCHO_PANEL = 460;
const SEPARACION_PANEL = 8;
const FLECHA = '<span class="flecha" aria-hidden="true">&#9662;</span>';

/**
 * Una opción del panel: enlace al estado que deja elegida.
 * @param {{href: string, texto: string, marca: string, esActual: boolean, clase: string}} definicion - la opción.
 * @returns {string} el marcado de la opción.
 */
function opcion({ href, texto, marca, esActual, clase }) {
  const actual = esActual ? ' aria-current="true"' : "";
  return (
    `<a class="opcion ${clase}${esActual ? " actual" : ""}" href="${href}"${actual}>` +
    `<span class="texto-opcion">${escapar(texto)}</span><span class="marca-opcion">${escapar(marca)}</span></a>`
  );
}

/**
 * Cuántos alumnos y cuántos a llamar suma un grupo de carreras.
 * @param {object[]} carreras - filas de carreras.
 * @returns {string} la marca, 13 a llamar de 160.
 */
function marcaCarreras(carreras) {
  const alumnos = carreras.reduce((suma, fila) => suma + fila.Alumnos, 0);
  const aLlamar = carreras.reduce((suma, fila) => suma + fila.EnCapacidad, 0);
  return `${formatear(aLlamar, 0)} a llamar de ${formatear(alumnos, 0)}`;
}

/**
 * Las opciones del panel: toda la cohorte, y cada turno seguido de sus carreras, de más a menos alumnos.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string[]} las opciones.
 */
function opcionesCarrera(estado, datos, pagina) {
  const carreras = datos.consultas.carreras;
  const todas = opcion({
    href: enlace(estado, { carrera: "", turno: "" }, pagina),
    texto: "Todas las carreras",
    marca: marcaCarreras(carreras),
    esActual: !estado.carrera && !estado.turno,
    clase: "",
  });
  const porTurno = TURNOS.flatMap((turno) => {
    const delTurno = carreras
      .filter((fila) => fila.Turno === turno)
      .sort((a, b) => b.Alumnos - a.Alumnos || a.Carrera.localeCompare(b.Carrera));
    const cabeza = opcion({
      href: enlace(estado, { carrera: "", turno }, pagina),
      texto: `Turno ${turno}`,
      marca: marcaCarreras(delTurno),
      esActual: estado.turno === turno,
      clase: "turno",
    });
    const hijas = delTurno.map((fila) =>
      opcion({
        href: enlace(estado, { carrera: String(fila.CodigoCarrera), turno: "" }, pagina),
        texto: fila.Carrera,
        marca: marcaCarreras([fila]),
        esActual: estado.carrera === String(fila.CodigoCarrera),
        clase: "hija",
      }),
    );
    return [cabeza, ...hijas];
  });
  return [todas, ...porTurno];
}

/**
 * El chip Carrera y, si está abierto, su panel debajo, con una capa transparente que lo cierra al hacer clic
 * afuera.
 * @param {{x: number, y: number, w: number, h: number}} hueco - zona huecoCabecera.
 * @param {object} estado - estado de la URL.
 * @param {object} datos - datos.json.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado del chip y del panel.
 */
export function armarChipCarrera(hueco, estado, datos, pagina) {
  const filtro = nombreFiltro(datos, estado);
  const href = enlace(estado, { panel: estado.panel ? "" : "carrera" }, pagina);
  const chip = caja(
    hueco,
    `<a class="chip${filtro ? " elegido" : ""}" href="${href}" title="${escapar(filtro || "Todas las carreras")}">` +
      `<span class="rotulo-chip">Carrera</span><span class="valor-chip">${escapar(filtro || "Todas")}</span>${FLECHA}</a>`,
  );
  if (!estado.panel) {
    return chip;
  }
  const opciones = opcionesCarrera(estado, datos, pagina);
  const cerrar = enlace(estado, {}, pagina);
  const zona = {
    x: hueco.x,
    y: hueco.y + hueco.h + SEPARACION_PANEL,
    w: ANCHO_PANEL,
    h: opciones.length * ALTO_OPCION + ALTO_CABEZA_PANEL,
  };
  const cabeza =
    `<div class="cabeza-panel"><span>Carrera, por turno. La capacidad de ${datos.consultas.resumen[0].Capacidad} ` +
    `es de toda la cohorte</span>` +
    `<a class="cerrar" href="${cerrar}">Cerrar</a></div>`;
  return (
    chip +
    `<a class="capa-cierre" href="${cerrar}" aria-label="Cerrar el panel"></a>` +
    caja(zona, `${cabeza}<div class="opciones">${opciones.join("")}</div>`, "panel-filtro")
  );
}
