// Propósito : reúne lo que comparten las páginas del prototipo: lectura de los tokens, las fotos y datos.json,
//             formato de cifras y de probabilidades, y piezas de marcado.
// Entradas  : tokens.json y fotos/fotos.json del reporte, y las filas de datos.json.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal, como la spec; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
// Una probabilidad que redondea a 0.0 % o a 100.0 % se dice como cota: la del modelo nunca es 0 ni 1.
const PROBABILIDAD_MAXIMA = 0.9995;
const PROBABILIDAD_MINIMA = 0.0005;
// Una cifra lleva un decimal bajo este tamaño y ninguno desde él, mirado después de redondear.
const DESDE_SIN_DECIMALES = 100;
// Una cifra se redondea antes a estos decimales: un empate no depende del error de punto flotante.
const DECIMALES_ESTABLES = 6;

/**
 * Lee los colores del modo oscuro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del reporte.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.oscuro).map(([rol, token]) => [rol, token.$value]));
}

/**
 * La ruta del recorte de cada foto, los mismos bytes que lleva la tabla del modelo.
 * @param {object} manifiesto - fotos.json.
 * @returns {Map<string, string>} la ruta de la imagen de cada categoría.
 */
export function leerFotos(manifiesto) {
  return new Map(manifiesto.fotos.map((foto) => [foto.categoria, `fotos/recortes/${foto.id}.jpg`]));
}

// Lectura de datos.json

/**
 * El valor de una métrica del modelo.
 * @param {object} datos - datos.json.
 * @param {string} modelo - logística, regla, azar, boosting o sensibilidad.
 * @param {string} codigo - K1, K2, K3 o K5.
 * @param {string} muestra - prueba o media de validación.
 * @returns {number} el valor.
 * @throws {Error} si la métrica no está.
 */
export function metrica(datos, modelo, codigo, muestra) {
  const fila = datos.consultas.metricas.find(
    (candidata) => candidata.Modelo === modelo && candidata.Metrica === codigo && candidata.Muestra === muestra,
  );
  if (!fila) {
    throw new Error(`Falta la métrica ${codigo} de ${modelo} en ${muestra}`);
  }
  return fila.Valor;
}

/**
 * La ventaja del modelo sobre la regla simple en abandonos encontrados, en puntos.
 * @param {object} datos - datos.json.
 * @param {string} muestra - prueba o media de validación.
 * @returns {string} el texto con un decimal, 6.2.
 */
export function ventaja(datos, muestra) {
  return formatear(100 * (metrica(datos, "logística", "K2", muestra) - metrica(datos, "regla", "K2", muestra)));
}

/**
 * La fila de una variable del catálogo.
 * @param {object} datos - datos.json.
 * @param {string} variable - nombre técnico.
 * @returns {object} la fila de variables.
 * @throws {Error} si la variable no está en el catálogo.
 */
export function leerVariable(datos, variable) {
  const fila = datos.consultas.variables.find((candidata) => candidata.Variable === variable);
  if (!fila) {
    throw new Error(`La variable ${variable} no está en el catálogo`);
  }
  return fila;
}

// Formato

/**
 * Escribe una cifra con el separador de miles y sin signo.
 * @param {number} tamano - la cifra, sin signo.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} el texto, 3,539.
 */
function escribirNumero(tamano, decimales) {
  return tamano.toLocaleString(FORMATO, { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
}

/**
 * Formatea una cifra según su tamaño: un decimal bajo 100 y ninguno desde 100, a la mitad hacia arriba.
 * @param {number} valor - la cifra.
 * @returns {string} la cifra con coma de miles, punto decimal y menos tipográfico: 47.6 o 129.
 */
export function formatear(valor) {
  const tamano = Number(Math.abs(valor).toFixed(DECIMALES_ESTABLES));
  const conDecimal = Math.floor(tamano * 10 + 0.5) / 10;
  const texto =
    conDecimal >= DESDE_SIN_DECIMALES ? escribirNumero(Math.floor(tamano + 0.5), 0) : escribirNumero(conDecimal, 1);
  return valor < 0 && conDecimal !== 0 ? MENOS + texto : texto;
}

/**
 * Formatea una cuenta: alumnos, llamadas o abandonos.
 * @param {number} cuenta - un entero.
 * @returns {string} la cuenta con coma de miles.
 */
export function entero(cuenta) {
  return escribirNumero(cuenta, 0);
}

/**
 * Una fracción como porcentaje, según su tamaño.
 * @param {number} fraccion - valor de 0 a 1.
 * @returns {string} el texto, 44.4 % o 100 %.
 */
export function porcentaje(fraccion) {
  return `${formatear(100 * fraccion)} %`;
}

/**
 * Un dato que llega con 4 decimales (recall, tasa, probabilidad) como porcentaje, a la mitad hacia arriba sobre esos 4
 * decimales (D50): el producto en coma flotante daría 41.4 % para 0.4145 y el modelo semántico da 41.5 %.
 * @param {number} fraccion - valor de 0 a 1, con 4 decimales.
 * @returns {string} el texto, 41.5 %.
 */
export function porcentajeDato(fraccion) {
  return `${formatear(Math.round(fraccion * 10000) / 100)} %`;
}

/**
 * Una probabilidad del modelo con un decimal, o su cota si redondea a 0.0 % o a 100.0 %.
 * Redondea a la mitad hacia arriba sobre sus 4 decimales, en enteros (D50): el producto en coma
 * flotante daría 88.6 % para 0.8865 y el modelo semántico da 88.7 %.
 * @param {number} probabilidad - valor de 0 a 1, con 4 decimales.
 * @returns {string} el texto, 97.3 % o más de 99.9 %.
 */
export function textoProbabilidad(probabilidad) {
  if (probabilidad >= PROBABILIDAD_MAXIMA) {
    return "más de 99.9 %";
  }
  if (probabilidad < PROBABILIDAD_MINIMA) {
    return "menos de 0.1 %";
  }
  return porcentajeDato(probabilidad);
}

/**
 * Pone en mayúscula la primera letra de un texto.
 * @param {string} texto - el texto.
 * @returns {string} el texto con mayúscula inicial.
 */
export function iniciarMayuscula(texto) {
  return texto.charAt(0).toUpperCase() + texto.slice(1);
}

/**
 * Escapa un texto para insertarlo en HTML.
 * @param {string} texto - el texto.
 * @returns {string} el texto escapado.
 */
export function escapar(texto) {
  return String(texto).replace(/[&<>"]/g, (caracter) => `&#${caracter.charCodeAt(0)};`);
}

// Piezas de marcado

/**
 * Bloque absoluto en el lienzo de 1920x1080.
 * @param {{x: number, y: number, w: number, h: number}} zona - posición y tamaño.
 * @param {string} contenido - marcado interior.
 * @param {string} [clase] - clases CSS.
 * @returns {string} el div posicionado.
 */
export function caja(zona, contenido, clase = "") {
  return (
    `<div class="abs ${clase}" style="left:${zona.x}px;top:${zona.y}px;width:${zona.w}px;height:${zona.h}px">` +
    `${contenido}</div>`
  );
}

/**
 * Un botón que pide un cambio de estado al hacer clic.
 * @param {object} cambio - las claves del estado que cambian.
 * @param {string} contenido - marcado interior.
 * @param {string} [clase] - clases CSS.
 * @param {boolean} [esElegido] - si está elegido; se anuncia a los lectores de pantalla.
 * @returns {string} el marcado del botón.
 */
export function pulsador(cambio, contenido, clase = "", esElegido = false) {
  return (
    `<button type="button" class="${clase}${esElegido ? " elegido" : ""}" aria-pressed="${esElegido}" ` +
    `data-cambio="${escapar(JSON.stringify(cambio))}">${contenido}</button>`
  );
}
