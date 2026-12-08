// Propósito : reúne lo que comparten las páginas del prototipo: lectura de datos.json, formato de cifras
//             con la convención del reporte, color de una varianza y piezas de SVG.
// Entradas  : las filas de datos.json y los colores de los tokens del nivel estratégico.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan punto de miles y coma decimal, como la spec; el signo menos es U+2212.
const FORMATO = "de-DE";
const MENOS = "−";
export const MESES_CORTOS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"];
export const MES_CIERRE = 9;
export const FECHA_CORTE = "30/09/2026";

/**
 * Lee los colores del modo claro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del nivel.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.claro).map(([rol, token]) => [rol, token.$value]));
}

/**
 * Busca la única fila de una consulta que cumple una condición.
 * @param {object} datos - datos.json.
 * @param {string} consulta - nombre de la consulta.
 * @param {string} columna - columna de la condición.
 * @param {*} valor - valor exigido.
 * @returns {object} la fila.
 * @throws {Error} si no hay exactamente una fila.
 */
export function fila(datos, consulta, columna, valor) {
  const filas = datos.consultas[consulta].filter((candidata) => candidata[columna] === valor);
  if (filas.length !== 1) {
    throw new Error(`Fila inválida en ${consulta}: ${filas.length} filas con ${columna} = ${valor}`);
  }
  return filas[0];
}

/**
 * Formatea un número sin signo forzado.
 * @param {number} valor - la cifra.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la cifra con punto de miles, coma decimal y menos tipográfico.
 */
export function formatear(valor, decimales) {
  const texto = Math.abs(valor).toLocaleString(FORMATO, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return valor < 0 && Number(texto.replace(/\./g, "").replace(",", ".")) !== 0 ? MENOS + texto : texto;
}

/**
 * Formatea una varianza con su signo siempre visible.
 * @param {number} valor - la varianza.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la varianza con «+» o «−».
 */
export function conSigno(valor, decimales) {
  const texto = formatear(Math.abs(valor), decimales);
  if (Number(texto.replace(/\./g, "").replace(",", ".")) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
}

/**
 * Variación relativa contra una referencia, con el signo del resultado: positiva si mejora.
 * @param {number} real - valor real.
 * @param {number} referencia - plan o año anterior.
 * @returns {number} la variación en porcentaje sobre el valor absoluto de la referencia.
 */
export function variacionPorcentual(real, referencia) {
  return (100 * (real - referencia)) / Math.abs(referencia);
}

/**
 * Color de una varianza según si mejora o empeora el indicador, no según su signo.
 * @param {number} delta - real menos referencia.
 * @param {boolean} esMejorSiSube - si subir mejora el indicador.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el color de bien o de falla.
 */
export function colorVarianza(delta, esMejorSiSube, colores) {
  return delta >= 0 === esMejorSiSube ? colores.bien : colores.falla;
}

/**
 * Escapa un texto para insertarlo en HTML.
 * @param {string} texto - el texto.
 * @returns {string} el texto escapado.
 */
export function escapar(texto) {
  return String(texto).replace(/[&<>"]/g, (caracter) => `&#${caracter.charCodeAt(0)};`);
}

/**
 * Trayecto SVG de un rectángulo entre dos alturas.
 * @param {number} x - borde izquierdo.
 * @param {number} ancho - ancho.
 * @param {number} yA - una altura.
 * @param {number} yB - la otra altura.
 * @returns {string} el atributo d.
 */
export function rectangulo(x, ancho, yA, yB) {
  const arriba = Math.min(yA, yB);
  const abajo = Math.max(yA, yB);
  return `M${x} ${arriba}H${x + ancho}V${abajo}H${x}Z`;
}

/**
 * Patrón de rayado del forecast (FC), con un id propio por SVG.
 * @param {string} id - id del patrón.
 * @param {string} color - color de la raya.
 * @returns {string} el bloque defs.
 */
export function patronRayado(id, color) {
  return (
    `<defs><pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
    `<rect width="6" height="6" fill="#FFFFFF"/><rect width="2.5" height="6" fill="${color}"/></pattern></defs>`
  );
}

/**
 * Bloque absoluto en el lienzo de 1920x1080.
 * @param {{x: number, y: number, w: number, h: number}} zona - posición y tamaño.
 * @param {string} contenido - marcado interior.
 * @param {string} [clase] - clases CSS.
 * @param {string} [estilo] - declaraciones CSS que se suman a la posición.
 * @returns {string} el div posicionado.
 */
export function caja(zona, contenido, clase = "", estilo = "") {
  return (
    `<div class="abs ${clase}" style="left:${zona.x}px;top:${zona.y}px;width:${zona.w}px;height:${zona.h}px;${estilo}">` +
    `${contenido}</div>`
  );
}
