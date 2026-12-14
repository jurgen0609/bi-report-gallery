// Propósito : dibuja la página 1, «Lista de acción» (dirección B): la lista ordenada por riesgo en las columnas 1 a
//             3 y, en la columna 4, las 3 cifras (D34) y las razones más frecuentes, separadas en atendibles y de
//             contexto (D36). No muestra quién abandonó (D12).
// Entradas  : datos.json (lista, carreras, razones, variables, resumen y metricas), el estado del chip Carrera y
//             los colores de los tokens.
// Salidas   : el titular y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  entraEnFiltro,
  escapar,
  etiquetaContexto,
  formatear,
  fraseTitular,
  metrica,
  nombreCarrera,
  nombreFiltro,
  nombreRazon,
  puntos,
  razonesFrecuentes,
  textoProbabilidad,
} from "./comun.js";

const ZONA_LISTA = { x: 48, y: 156, w: 1362, h: 876 };
const X_COLUMNA_4 = 1434;
const ANCHO_COLUMNA_4 = 438;
const ZONAS_CIFRAS = [
  { x: X_COLUMNA_4, y: 156, w: ANCHO_COLUMNA_4, h: 120 },
  { x: X_COLUMNA_4, y: 300, w: ANCHO_COLUMNA_4, h: 120 },
  { x: X_COLUMNA_4, y: 444, w: ANCHO_COLUMNA_4, h: 156 },
];
const ZONA_RAZONES = { x: X_COLUMNA_4, y: 624, w: ANCHO_COLUMNA_4, h: 408 };
// Umbral de entrada del modelo sobre la regla (D4), en fracción de recall.
const UMBRAL_ENTRADA = 0.05;
const RAZONES_ATENDIBLES = 5;
const RAZONES_CONTEXTO = 3;
const ANCHO_BARRA_PROBABILIDAD = 72;
const ANCHO_BARRA_RAZON = 250;
// Caracteres que entran en una línea del titular a 28 px en 1,824 px; más largo, el titular pierde una parte.
const LARGO_TITULAR = 125;

/**
 * Lo que la página necesita del filtro: los alumnos que quedan, los que están en la capacidad y su abandono
 * esperado.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {{filas: object[], aLlamar: object[], esperado: number, resumen: object, filtro: string}} el recorte.
 */
function recortar(datos, estado) {
  const resumen = datos.consultas.resumen[0];
  const filas = datos.consultas.lista.filter((fila) => entraEnFiltro(fila, estado));
  const aLlamar = filas.filter((fila) => fila.EnCapacidad);
  // Sin filtro, K4 sale de la consulta; con filtro, la suma de las probabilidades a 4 decimales, como C13.
  const esperado =
    aLlamar.length === resumen.Capacidad
      ? resumen.AbandonoEsperado
      : Math.round(aLlamar.reduce((suma, fila) => suma + fila.Probabilidad * 10000, 0)) / 10000;
  const filtro = nombreFiltro(datos, estado);
  // Dentro de una frase, el turno va en minúscula: «del turno nocturno».
  const deFiltro = estado.turno ? `del turno ${estado.turno}` : `de ${filtro}`;
  return { filas, aLlamar, esperado, resumen, filtro, deFiltro };
}

/**
 * El sujeto del titular: los a llamar, de toda la cohorte o del filtro.
 * @param {object} recorte - el recorte del filtro.
 * @returns {string} el comienzo del titular.
 */
function sujetoTitular(recorte) {
  const { aLlamar, resumen, filtro } = recorte;
  if (!filtro) {
    return `${resumen.Capacidad} a llamar esta semana`;
  }
  return `${aLlamar.length} de los ${resumen.Capacidad} a llamar ${aLlamar.length === 1 ? "es" : "son"} ${recorte.deFiltro}`;
}

/**
 * El titular de hallazgo: a cuántos llamar, cuántos abandonos espera el modelo y el motivo más común.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} recorte - el recorte del filtro.
 * @returns {string} el titular.
 */
function titular(datos, estado, recorte) {
  const { filas, aLlamar, esperado, resumen } = recorte;
  if (!aLlamar.length) {
    const primero = filas[0];
    return (
      `Ninguno de los ${resumen.Capacidad} a llamar es ${recorte.deFiltro}: su alumno de mayor riesgo está en el ` +
      `puesto ${primero.Puesto}, con ${textoProbabilidad(primero.Probabilidad)}`
    );
  }
  const [masComun] = razonesFrecuentes(datos, estado);
  const sujeto = sujetoTitular(recorte);
  const abandonos =
    esperado < 1 ? "menos de 1 abandono esperado" : `unos ${formatear(esperado, 0)} abandonos esperados`;
  const motivo = `motivo más común: ${fraseTitular(datos, masComun.Variable)} (${masComun.Alumnos} de ${aLlamar.length})`;
  // Con una carrera de nombre largo se suelta primero el abandono esperado, que la tarjeta ya da, y después el motivo.
  const variantes = [`${sujeto}, con ${abandonos}; ${motivo}`, `${sujeto}; ${motivo}`, `${sujeto}, con ${abandonos}`];
  return variantes.find((variante) => variante.length <= LARGO_TITULAR) ?? sujeto;
}

/**
 * Una cifra de la columna 4.
 * @param {{x: number, y: number, w: number, h: number}} zona - posición.
 * @param {{etiqueta: string, valor: string, linea: string, nota?: string}} cifra - lo que dice.
 * @returns {string} el marcado de la tarjeta.
 */
function tarjeta(zona, { etiqueta, valor, linea, nota = "" }) {
  return caja(
    zona,
    `<p class="etiqueta">${escapar(etiqueta)}</p><p class="valor">${valor}</p>` +
      `${linea ? `<p class="linea-tarjeta">${linea}</p>` : ""}${nota ? `<p class="nota-tarjeta">${nota}</p>` : ""}`,
    "panel tarjeta",
  );
}

/**
 * Las 3 cifras de la columna 4 (D34): a llamar, abandono esperado (K4) y ventaja sobre la regla en la prueba, con la
 * de validación en texto menor.
 * @param {object} datos - datos.json.
 * @param {object} recorte - el recorte del filtro.
 * @returns {string} el marcado de las tarjetas.
 */
function dibujarCifras(datos, recorte) {
  const { filas, aLlamar, esperado, resumen, filtro } = recorte;
  const ventajaValidacion =
    metrica(datos, "logística", "K2", "media de validación") - metrica(datos, "regla", "K2", "media de validación");
  const deCuantos = filtro
    ? `de sus ${formatear(filas.length, 0)} alumnos; la capacidad es de toda la cohorte`
    : `el 15 % de mayor riesgo de los ${formatear(resumen.Alumnos, 0)} de la cohorte`;
  return (
    tarjeta(ZONAS_CIFRAS[0], {
      etiqueta: filtro ? `A llamar esta semana, ${filtro}` : "A llamar esta semana",
      valor: formatear(aLlamar.length, 0),
      linea: deCuantos,
    }) +
    tarjeta(ZONAS_CIFRAS[1], {
      etiqueta: "Abandono esperado entre ellos",
      valor: formatear(esperado, 1),
      linea: "la suma de sus probabilidades",
    }) +
    tarjeta(ZONAS_CIFRAS[2], {
      etiqueta: `Abandonos hallados entre los ${resumen.Capacidad}, en la prueba`,
      valor: `${resumen.HalladosModelo} <span class="unidad">contra ${resumen.HalladosRegla} de la regla</span>`,
      linea: filtro ? "De toda la cohorte: el chip no la filtra" : "",
      nota: `${puntos(ventajaValidacion)} de ventaja en validación, umbral ${puntos(UMBRAL_ENTRADA, 0)}`,
    })
  );
}

/**
 * Una razón de la lista: las de contexto en gris con su etiqueta (D36).
 * @param {string|null} texto - texto de la razón.
 * @param {boolean} esAtendible - si el tutor la puede atender.
 * @returns {string} la celda.
 */
function celdaRazon(texto, esAtendible) {
  if (!texto) {
    return '<span class="razon vigilar"></span>';
  }
  const clase = esAtendible ? "razon vigilar" : "razon de-contexto vigilar";
  return `<span class="${clase}">${esAtendible ? "" : etiquetaContexto()}${escapar(texto)}</span>`;
}

/**
 * Una fila de la lista: en el color de acción si está en la capacidad; en gris si no.
 * @param {object} fila - fila de la lista.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la fila.
 */
function filaAlumno(fila, colores) {
  const ancho = Math.max(1, Math.round(fila.Probabilidad * ANCHO_BARRA_PROBABILIDAD));
  const color = fila.EnCapacidad ? colores.accion : colores.principal;
  const barra =
    `<svg width="${ANCHO_BARRA_PROBABILIDAD}" height="6" aria-hidden="true">` +
    `<rect width="${ANCHO_BARRA_PROBABILIDAD}" height="6" fill="${colores.borde}"/>` +
    `<rect width="${ancho}" height="6" fill="${color}"/></svg>`;
  return (
    `<div class="fila-alumno${fila.EnCapacidad ? " a-llamar" : ""}">` +
    `<span class="puesto">${fila.Puesto}</span><span class="id">${fila.IdAlumno}</span>` +
    `<span class="carrera vigilar">${escapar(nombreCarrera(fila))}</span>` +
    `<span class="probabilidad"><span>${textoProbabilidad(fila.Probabilidad)}</span>${barra}</span>` +
    celdaRazon(fila.Razon1, fila.Atendible1) +
    celdaRazon(fila.Razon2, fila.Atendible2) +
    celdaRazon(fila.Razon3, fila.Atendible3) +
    "</div>"
  );
}

/**
 * La lista ordenada por riesgo, con la línea donde termina la capacidad.
 * @param {object} recorte - el recorte del filtro.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel de la lista.
 */
function dibujarListaOrdenada(recorte, colores) {
  const { filas, aLlamar, resumen, filtro } = recorte;
  const muestra = (color) =>
    `<svg width="14" height="14" aria-hidden="true"><rect width="14" height="14" fill="${color}"/></svg>`;
  const leyenda =
    `<div class="leyenda"><span>${muestra(colores.accion)}A llamar esta semana</span>` +
    `<span>${muestra(colores.principal)}Fuera de la capacidad</span>` +
    `<span>${etiquetaContexto()}razón que el tutor no puede atender</span></div>`;
  const alcance = filtro
    ? `${formatear(filas.length, 0)} alumnos ${escapar(recorte.deFiltro)}; ${aLlamar.length} de ellos entre los ${resumen.Capacidad} a llamar`
    : `${formatear(resumen.Alumnos, 0)} alumnos de la cohorte de prueba; los ${resumen.Capacidad} primeros, a llamar`;
  const cierre =
    `<div class="fin-capacidad">Fin de la capacidad: ${aLlamar.length} a llamar${filtro ? ` de los ${resumen.Capacidad}` : ""}. ` +
    "Desde aquí, la semana siguiente</div>";
  const cuerpo = filas
    .map((fila, indice) => filaAlumno(fila, colores) + (indice === aLlamar.length - 1 ? cierre : ""))
    .join("");
  return caja(
    ZONA_LISTA,
    `<div class="cabeza-lista"><div><p class="titulo-panel">Lista ordenada por riesgo</p>` +
      `<p class="sub-panel">${alcance}</p></div>${leyenda}</div>` +
      `<div class="fila-alumno encabezado"><span class="puesto">Puesto</span><span class="id">Alumno</span>` +
      `<span>Carrera</span><span>Probabilidad de abandono</span><span>Razón 1</span><span>Razón 2</span>` +
      `<span>Razón 3, en el orden del modelo</span></div>` +
      `<div class="cuerpo-lista">${cuerpo}</div>`,
    "panel panel-lista",
  );
}

/**
 * Una barra de razón frecuente: cuántos de los a llamar la tienen entre sus 3.
 * @param {object} datos - datos.json.
 * @param {object} razon - fila de razonesFrecuentes.
 * @param {number} total - alumnos a llamar del filtro.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la fila.
 */
function filaRazon(datos, razon, total, colores) {
  const ancho = Math.max(2, Math.round((razon.Alumnos / total) * ANCHO_BARRA_RAZON));
  const color = razon.Atendible ? colores.serieSecundaria : colores.principal;
  return (
    `<div class="fila-razon${razon.Atendible ? "" : " de-contexto"}">` +
    `<p class="nombre-razon vigilar">${escapar(nombreRazon(datos, razon.Variable))}</p>` +
    `<div class="barra-razon"><svg width="${ANCHO_BARRA_RAZON}" height="10" aria-hidden="true">` +
    `<rect width="${ancho}" height="10" fill="${color}"/></svg>` +
    `<span class="cifra-razon">${razon.Alumnos} de ${total}</span></div></div>`
  );
}

/**
 * Las razones más frecuentes entre los a llamar, separadas en atendibles y de contexto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} recorte - el recorte del filtro.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarRazones(datos, estado, recorte, colores) {
  const total = recorte.aLlamar.length;
  const razones = razonesFrecuentes(datos, estado);
  const bloque = (titulo, filas) =>
    `<p class="subtitulo-razones">${titulo}</p>` +
    filas.map((razon) => filaRazon(datos, razon, total, colores)).join("");
  const contenido = total
    ? bloque(
        "Atendibles: la llamada puede ofrecer algo",
        razones.filter((razon) => razon.Atendible).slice(0, RAZONES_ATENDIBLES),
      ) +
      bloque(
        `${etiquetaContexto()}Explican el puntaje, no la llamada`,
        razones.filter((razon) => !razon.Atendible).slice(0, RAZONES_CONTEXTO),
      )
    : `<p class="sub-panel">Ningún alumno ${escapar(recorte.deFiltro)} está entre los ${recorte.resumen.Capacidad} a llamar.</p>`;
  const de = recorte.filtro ? `los ${total} a llamar ${escapar(recorte.deFiltro)}` : `los ${total} a llamar`;
  const alcance = total === 1 ? "Del único a llamar; tiene 3" : `Entre ${de}; cada uno tiene 3`;
  return caja(
    ZONA_RAZONES,
    `<p class="titulo-panel">Razones más frecuentes</p><p class="sub-panel">${alcance}</p>${contenido}`,
    "panel panel-razones",
  );
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarLista(datos, estado, colores) {
  const recorte = recortar(datos, estado);
  return {
    titular: titular(datos, estado, recorte),
    contenido:
      dibujarListaOrdenada(recorte, colores) +
      dibujarCifras(datos, recorte) +
      dibujarRazones(datos, estado, recorte, colores),
  };
}
