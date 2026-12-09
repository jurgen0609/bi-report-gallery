// Propósito : reúne lo que comparten las páginas del prototipo: lectura de datos.json, formato de cifras con la
//             convención del reporte, la marca de prioridad de la lista de acción y piezas de posición.
// Entradas  : las filas de datos.json y los colores del modo oscuro de los tokens del nivel operativo.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal, como la spec; el signo menos es U+2212.
const FORMATO = "es-PE";
const MENOS = "−";
const MINUTOS_POR_HORA = 60;
// Forma de cada prioridad, para no depender del color (spec, sección 5).
const FORMAS = { 1: "cuadrado", 2: "circulo", 3: "triangulo" };

/**
 * Lee los colores del modo oscuro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del nivel.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.oscuro).map(([rol, token]) => [rol, token.$value]));
}

/**
 * Devuelve las filas de una consulta que cumplen una condición.
 * @param {object} datos - datos.json.
 * @param {string} consulta - nombre de la consulta.
 * @param {string} columna - columna de la condición.
 * @param {*} valor - valor exigido.
 * @returns {object[]} las filas, en el orden de la consulta.
 */
export function filas(datos, consulta, columna, valor) {
  return datos.consultas[consulta].filter((candidata) => candidata[columna] === valor);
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
  const halladas = filas(datos, consulta, columna, valor);
  if (halladas.length !== 1) {
    throw new Error(`Fila inválida en ${consulta}: ${halladas.length} filas con ${columna} = ${valor}`);
  }
  return halladas[0];
}

/**
 * Formatea un número sin signo forzado.
 * @param {number} valor - la cifra.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la cifra con coma de miles, punto decimal y menos tipográfico.
 */
export function formatear(valor, decimales) {
  const texto = Math.abs(valor).toLocaleString(FORMATO, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return valor < 0 && Number(texto.replace(/,/g, "")) !== 0 ? MENOS + texto : texto;
}

/**
 * Formatea un desvío con su signo siempre visible, salvo el cero.
 * @param {number} valor - el desvío.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} el desvío con «+» o «−».
 */
export function conSigno(valor, decimales) {
  const texto = formatear(Math.abs(valor), decimales);
  if (Number(texto.replace(/,/g, "")) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
}

/**
 * Formatea minutos: enteros sin decimales y el resto con uno, como los guarda el gold.
 * @param {number} minutos - los minutos.
 * @returns {string} los minutos formateados, sin la unidad.
 */
export function formatearMinutos(minutos) {
  return formatear(minutos, Number.isInteger(minutos) ? 0 : 1);
}

/**
 * Minutos desde el inicio del turno hasta una hora de corte.
 * @param {object} corte - la fila de la consulta cortes.
 * @returns {number} los minutos transcurridos al corte.
 */
export function minutosAlCorte(corte) {
  return corte.IdHora * MINUTOS_POR_HORA;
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
 * Color de una prioridad de la lista de acción: rojo la 1, ámbar la 2 y gris la 3.
 * @param {number} prioridad - prioridad de la regla.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el color de la marca.
 */
export function colorPrioridad(prioridad, colores) {
  return { 1: colores.falla, 2: colores.aviso }[prioridad] ?? colores.tintaSuave;
}

/**
 * Marca de prioridad: cuadrado, círculo o triángulo con el número adentro.
 * @param {number} prioridad - prioridad de la regla, de 1 a 3.
 * @param {number} lado - lado del cuadro que la contiene, en px.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la marca.
 */
export function marcaPrioridad(prioridad, lado, colores) {
  const color = colorPrioridad(prioridad, colores);
  const mitad = lado / 2;
  const figuras = {
    cuadrado: `<rect x="1" y="1" width="${lado - 2}" height="${lado - 2}" fill="${color}"/>`,
    circulo: `<circle cx="${mitad}" cy="${mitad}" r="${mitad - 1}" fill="${color}"/>`,
    triangulo: `<path d="M${mitad} 1L${lado - 1} ${lado - 1}H1Z" fill="${color}"/>`,
  };
  // En el triángulo el número baja para quedar dentro de la base, donde la figura es más ancha.
  const yNumero = FORMAS[prioridad] === "triangulo" ? lado * 0.78 : mitad + lado * 0.18;
  return (
    `<svg width="${lado}" height="${lado}" viewBox="0 0 ${lado} ${lado}" role="img" aria-label="Prioridad ${prioridad}">` +
    `${figuras[FORMAS[prioridad]]}` +
    `<text x="${mitad}" y="${yNumero}" text-anchor="middle" font-size="${Math.round(lado * 0.5)}" font-weight="600" ` +
    `fill="${colores.lienzo}">${prioridad}</text></svg>`
  );
}

/**
 * Leyenda de las tres formas de la prioridad.
 * @param {number} lado - lado de cada marca, en px.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la leyenda.
 */
export function leyendaPrioridad(lado, colores) {
  const nombres = { 1: "Prioridad 1", 2: "Prioridad 2", 3: "Prioridad 3" };
  return (
    `<div class="leyenda-prioridad">` +
    Object.entries(nombres)
      .map(([prioridad, nombre]) => `<span>${marcaPrioridad(Number(prioridad), lado, colores)}${nombre}</span>`)
      .join("") +
    `</div>`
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
