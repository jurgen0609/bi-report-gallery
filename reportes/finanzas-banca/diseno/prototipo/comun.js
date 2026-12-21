// Propósito : reúne lo que comparten las páginas del prototipo: el estado de la URL (mes, producto, lista
//             abierta y ayuda), la lectura de datos.json, el formato de cifras y piezas de marcado.
// Entradas  : los parámetros de la URL, las filas de datos.json y los colores de los tokens de la propuesta.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
// Un empate como 0.175 llega con error de punto flotante: redondear antes a 6 decimales lo deja en un solo lado.
const DECIMALES_ESTABLES = 6;
// Desde 100 el decimal no aporta: la cifra va entera.
const DESDE_SIN_DECIMALES = 100;
export const ANIO = 2026;
export const MES_INICIAL = 9;
export const PRODUCTOS = ["Empresas", "MYPE", "Consumo", "Hipotecario"];
export const MESES = [
  "enero",
  "febrero",
  "marzo",
  "abril",
  "mayo",
  "junio",
  "julio",
  "agosto",
  "setiembre",
  "octubre",
  "noviembre",
  "diciembre",
];
export const MESES_CORTOS = [
  "ene.",
  "feb.",
  "mar.",
  "abr.",
  "may.",
  "jun.",
  "jul.",
  "ago.",
  "set.",
  "oct.",
  "nov.",
  "dic.",
];
// La lista abierta se pide con la clave del filtro; el chrome la nombra con su etiqueta.
export const PANELES = { Año: "anio", Mes: "mes" };
const FILTROS = ["mes", "producto", "panel", "ayuda"];
const AYUDAS = ["leer"];
// Qué dice cada color sin depender de él: un visto si mejora y un signo de admiración si empeora.
const TRAZOS_ESTADO = { bien: "M5 12.5l4.5 4.5L19 7.5", falla: "M12 4v10M12 19v.5" };

/**
 * Lee los colores del modo claro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json de la propuesta.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.claro).map(([rol, token]) => [rol, token.$value]));
}

// Estado en la URL

/**
 * Los meses que se pueden elegir: los del año de corte que trae el prototipo.
 * @param {object} datos - datos.json.
 * @returns {number[]} los meses, de enero al de corte.
 */
export function mesesElegibles(datos) {
  return datos.consultas.cierre.map((fila) => fila.Mes).sort((a, b) => a - b);
}

/**
 * Lee el estado de la URL y lo corrige contra los datos: un mes sin datos vuelve al de corte y un producto
 * desconocido, a todos.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - datos.json.
 * @returns {{mes: number, producto: string, panel: string, ayuda: string, caras: boolean}} el estado; cadena vacía
 *   en lo que no se eligió. Con caras, las lecturas se ven por su reverso: sirve para capturarlas.
 */
export function leerEstado(parametros, datos) {
  const meses = mesesElegibles(datos);
  const pedido = Number(parametros.get("mes"));
  const producto = parametros.get("producto") ?? "";
  const panel = parametros.get("panel") ?? "";
  const ayuda = parametros.get("ayuda") ?? "";
  return {
    mes: meses.includes(pedido) ? pedido : meses[meses.length - 1],
    producto: PRODUCTOS.includes(producto) ? producto : "",
    panel: Object.values(PANELES).includes(panel) ? panel : "",
    ayuda: AYUDAS.includes(ayuda) ? ayuda : "",
    caras: parametros.get("caras") === "1",
  };
}

/**
 * Arma el enlace a otro estado: el actual con los cambios pedidos, sin lo vacío ni el mes de corte.
 * @param {object} estado - el estado actual.
 * @param {object} cambios - filtros que cambian; cadena vacía para quitarlos.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el href relativo.
 */
export function enlace(estado, cambios, pagina) {
  const nuevo = { ...estado, panel: "", ayuda: "", ...cambios };
  const parametros = new URLSearchParams();
  for (const filtro of FILTROS) {
    const valor = filtro === "mes" && nuevo.mes === MES_INICIAL ? "" : nuevo[filtro];
    if (valor) {
      parametros.set(filtro, String(valor));
    }
  }
  const consulta = parametros.toString();
  return `${consulta ? `?${consulta}` : "?"}#${pagina}`;
}

// Lectura de datos.json

/**
 * Busca la única fila de una consulta que cumple todas las condiciones.
 * @param {object} datos - datos.json.
 * @param {string} consulta - nombre de la consulta.
 * @param {Record<string, *>} condiciones - columna y valor exigido; null pide el total.
 * @returns {object} la fila.
 * @throws {Error} si no hay exactamente una fila.
 */
export function fila(datos, consulta, condiciones) {
  const filas = datos.consultas[consulta].filter((candidata) =>
    Object.entries(condiciones).every(([columna, valor]) => candidata[columna] === valor),
  );
  if (filas.length !== 1) {
    throw new Error(`Fila inválida en ${consulta}: ${filas.length} filas con ${JSON.stringify(condiciones)}`);
  }
  return filas[0];
}

/**
 * Las filas de una consulta desde enero hasta el mes elegido, en orden.
 * @param {object} datos - datos.json.
 * @param {string} consulta - nombre de la consulta.
 * @param {Record<string, *>} condiciones - columna y valor exigido, sin el mes.
 * @param {number} hasta - último mes.
 * @returns {object[]} una fila por mes.
 */
export function serieMensual(datos, consulta, condiciones, hasta) {
  return datos.consultas[consulta]
    .filter(
      (candidata) =>
        candidata.Mes <= hasta && Object.entries(condiciones).every(([columna, valor]) => candidata[columna] === valor),
    )
    .sort((a, b) => a.Mes - b.Mes);
}

// Formato de cifras

/**
 * Escribe un número con los decimales pedidos. Fuera de este archivo solo la usa el piso de un eje, que va entero;
 * lo demás va con formatear.
 * @param {number} valor - la cifra.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la cifra con coma de miles, punto decimal y menos tipográfico.
 */
export function escribirNumero(valor, decimales) {
  const texto = Number(Math.abs(valor).toFixed(DECIMALES_ESTABLES)).toLocaleString(FORMATO, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return valor < 0 && leerNumero(texto) !== 0 ? MENOS + texto : texto;
}

/**
 * Formatea una cifra del reporte: un decimal si es menor que 100 y ninguno desde 100, sin contar el signo.
 * @param {number} valor - la cifra.
 * @returns {string} la cifra; 99.96 se escribe «100».
 */
export function formatear(valor) {
  const conDecimal = escribirNumero(valor, 1);
  return leerNumero(conDecimal) < DESDE_SIN_DECIMALES ? conDecimal : escribirNumero(valor, 0);
}

/**
 * El tamaño de una cifra ya escrita, sin su signo.
 * @param {string} texto - la cifra escrita.
 * @returns {number} su valor absoluto.
 */
function leerNumero(texto) {
  return Number(texto.replace(/[,−]/g, ""));
}

/**
 * Formatea una varianza con su signo siempre visible, salvo que redondee a cero.
 * @param {number} valor - la varianza.
 * @returns {string} la varianza con «+» o «−».
 */
export function conSigno(valor) {
  const texto = formatear(Math.abs(valor));
  if (leerNumero(texto) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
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
 * Pone en mayúscula la primera letra.
 * @param {string} texto - el texto.
 * @returns {string} el texto con mayúscula inicial.
 */
export function mayuscula(texto) {
  return texto[0].toUpperCase() + texto.slice(1);
}

/**
 * El período acumulado hasta el mes elegido, para los encabezados.
 * @param {number} mes - mes elegido.
 * @returns {string} «enero» o «enero a julio».
 */
export function periodo(mes) {
  return mes === 1 ? MESES[0] : `${MESES[0]} a ${MESES[mes - 1]}`;
}

/**
 * El mes de cierre dentro de una frase.
 * @param {number} mes - mes elegido.
 * @returns {string} «en enero» o «a julio».
 */
export function hastaMes(mes) {
  return `${mes === 1 ? "en" : "a"} ${MESES[mes - 1]}`;
}

/**
 * La variación de una cifra vs su referencia, en %.
 * @param {number} valor - la cifra.
 * @param {number} referencia - el plan.
 * @returns {string} la variación con su signo.
 */
export function variacion(valor, referencia) {
  return `${conSigno(100 * (valor / referencia - 1))} %`;
}

// Diferencias con el plan

/**
 * La diferencia de un producto o del banco con el plan en una línea del estado de resultados.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {string|null} producto - el producto, o null para el banco.
 * @param {number} orden - número de orden de la línea.
 * @returns {number} real menos plan; negativo resta a la utilidad.
 */
export function brechaLinea(datos, mes, producto, orden) {
  const linea = fila(datos, "resultado", { Mes: mes, Producto: producto, Orden: orden });
  return linea.Ejecutado - linea.Plan;
}

/**
 * Lo que le falta a un producto o al banco para su meta de desembolsos.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {string|null} producto - el producto, o null para el banco.
 * @returns {number} meta menos real, en millones.
 */
export function faltaDesembolsos(datos, mes, producto) {
  const cartera = fila(datos, "cartera_producto", { Mes: mes, Producto: producto });
  return cartera.DesembolsosMeta - cartera.Desembolsos;
}

/**
 * El elemento con el valor más alto: así se elige el foco, por tamaño en millones.
 * @param {T[]} elementos - los candidatos.
 * @param {(elemento: T) => number} medir - el tamaño de cada uno.
 * @returns {T} el mayor; en un empate, el primero.
 * @template T
 */
export function elegirMayor(elementos, medir) {
  return elementos.reduce((elegido, candidato) => (medir(candidato) > medir(elegido) ? candidato : elegido));
}

// Escalas

/**
 * Piso del eje de un gráfico que no empieza en cero: la regla de la medida «Puente Piso Eje» del modelo.
 * @param {number[]} niveles - los valores que dibuja el gráfico.
 * @returns {number} el piso, múltiplo de 50 y nunca negativo.
 */
export function pisoEje(niveles) {
  const minimo = Math.min(...niveles);
  const maximo = Math.max(...niveles);
  return Math.max(Math.floor((minimo - (maximo - minimo) * 0.5) / 50) * 50, 0);
}

// Piezas de marcado

/**
 * Bloque absoluto en el lienzo de 1920x1080.
 * @param {{x: number, y: number, w: number, h: number}} zona - posición y tamaño.
 * @param {string} contenido - marcado interior.
 * @param {string} [clase] - clases CSS.
 * @param {string} [atributos] - atributos extra, como data-bloque.
 * @returns {string} el div posicionado.
 */
export function caja(zona, contenido, clase = "", atributos = "") {
  return (
    `<div class="abs ${clase}" ${atributos} style="left:${zona.x}px;top:${zona.y}px;width:${zona.w}px;height:${zona.h}px">` +
    `${contenido}</div>`
  );
}

/**
 * El símbolo que acompaña al color de una cifra que mejora o empeora.
 * @param {string} estado - «bien» o «falla».
 * @returns {string} el SVG.
 */
export function marcaEstado(estado) {
  return `<svg class="marca-estado" viewBox="0 0 24 24" role="img" aria-label="${estado === "bien" ? "Mejora" : "Empeora"}"><path d="${TRAZOS_ESTADO[estado]}"/></svg>`;
}

/**
 * Chip de varianza: el color y el símbolo dicen si mejora o empeora, no el signo.
 * @param {number} delta - real menos referencia.
 * @param {boolean} esMejorSiSube - si subir mejora el indicador.
 * @param {string} texto - la cifra y su referencia.
 * @returns {string} el marcado del chip.
 */
export function chip(delta, esMejorSiSube, texto) {
  // Una varianza que redondea a cero no mejora ni empeora: va sin color.
  if (leerNumero(formatear(delta)) === 0) {
    return `<span class="chip neutro">${escapar(texto)}</span>`;
  }
  const estado = delta > 0 === esMejorSiSube ? "bien" : "falla";
  return `<span class="chip ${estado}">${marcaEstado(estado)}${escapar(texto)}</span>`;
}

/**
 * Leyenda dibujada: la muestra de cada trazo con su nombre.
 * @param {string[][]} entradas - clase de la muestra y texto de cada una.
 * @returns {string} el marcado de la leyenda.
 */
function leyenda(entradas) {
  const claves = entradas
    .map(([muestra, texto]) => `<span class="clave"><i class="muestra ${muestra}"></i>${escapar(texto)}</span>`)
    .join("");
  return `<div class="leyenda">${claves}</div>`;
}

/**
 * El encabezado de un bloque: título, subtítulo y, a la derecha, su leyenda.
 * @param {object} zona - posición y tamaño.
 * @param {string} titulo - título del bloque.
 * @param {{texto: string, esLectura?: boolean}} subtitulo - el texto y si concluye algo o solo guía.
 * @param {string[][]} [claves] - entradas de la leyenda.
 * @returns {string} el marcado.
 */
export function encabezado(zona, titulo, subtitulo, claves = []) {
  const prosa = subtitulo.esLectura ? " data-prosa" : "";
  return caja(
    zona,
    `<div class="fila-titulo"><h2>${escapar(titulo)}</h2>${claves.length ? leyenda(claves) : ""}</div>` +
      `<p class="sub"${prosa}>${escapar(subtitulo.texto)}</p>`,
    "seccion",
  );
}

/**
 * Patrón de rayado de lo que todavía no es real, con un id propio por SVG.
 * @param {string} id - id del patrón.
 * @param {string} color - color de la raya.
 * @param {string} fondo - color del fondo.
 * @returns {string} el bloque defs.
 */
export function patronRayado(id, color, fondo) {
  return (
    `<defs><pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
    `<rect width="6" height="6" fill="${fondo}"/><rect width="2.5" height="6" fill="${color}"/></pattern></defs>`
  );
}

/**
 * Minigráfica de línea, con el plan punteado si lo hay; la escala es propia de la fila.
 * @param {number[]} serie - valores de enero al mes elegido.
 * @param {(number|null)[]} guia - plan de cada mes, o vacía.
 * @param {{ancho: number, alto: number}} medida - tamaño del dibujo.
 * @returns {string} el SVG.
 */
export function chispa(serie, guia, medida) {
  const conGuia = guia.filter((valor) => valor !== null);
  const todos = serie.concat(conGuia);
  const minimo = Math.min(...todos);
  const maximo = Math.max(...todos);
  const rango = maximo - minimo || 1;
  const punto = (valor, indice, total) =>
    `${((indice * medida.ancho) / Math.max(total - 1, 1)).toFixed(1)},${(medida.alto - ((valor - minimo) / rango) * medida.alto).toFixed(1)}`;
  const linea = (valores) => valores.map((valor, indice) => punto(valor, indice, valores.length)).join(" ");
  const plan = conGuia.length === guia.length && guia.length ? `<polyline class="guia" points="${linea(guia)}"/>` : "";
  const [x, y] = punto(serie[serie.length - 1], serie.length - 1, serie.length).split(",");
  return (
    `<svg class="chispa" width="${medida.ancho + 8}" height="${medida.alto + 8}" viewBox="-4 -4 ${medida.ancho + 8} ${medida.alto + 8}" aria-hidden="true">` +
    `${plan}<polyline points="${linea(serie)}"/><circle cx="${x}" cy="${y}" r="3.5"/></svg>`
  );
}
