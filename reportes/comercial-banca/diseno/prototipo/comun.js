// Propósito : reúne lo que comparten las páginas del prototipo: estado de los filtros en la URL, lectura de
//             datos.json por semana, zona y producto, formato de cifras, regla de madurez y piezas de SVG.
// Entradas  : la URL de la página, las filas de datos.json y los colores de los tokens del nivel táctico.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal, como la spec; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
export const FECHA_CORTE = "30/09/2026";
export const MES_CORTE = 202609;
export const SEMANA_INICIAL = "2026-S39";
// Regla de madurez: una cohorte con menos de este porcentaje de decididas no se compara con el año anterior.
export const UMBRAL_MADUREZ = 80;
export const ZONAS = ["Centro", "Lima Centro", "Lima Norte", "Lima Sur y Este", "Norte", "Sur"];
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
const FILTROS = ["semana", "zona", "producto", "agencia", "panel", "ayuda"];

/**
 * Lee los colores del modo claro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del nivel.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.claro).map(([rol, token]) => [rol, token.$value]));
}

// Estado en la URL

/**
 * Lee el estado de los filtros de la URL y lo corrige contra los datos: una semana que no existe vuelve a la
 * inicial y una agencia fija su zona.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - datos.json.
 * @returns {{semana: string, zona: string, producto: string, agencia: string, panel: string, ayuda: string}}
 *   el estado, con cadena vacía en lo que no se eligió.
 */
export function leerEstado(parametros, datos) {
  const estado = Object.fromEntries(FILTROS.map((filtro) => [filtro, parametros.get(filtro) ?? ""]));
  if (!datos.consultas.semanas.some((semana) => semana.Clave === estado.semana)) {
    estado.semana = SEMANA_INICIAL;
  }
  const agencia = datos.consultas.agencias.find((candidata) => candidata.CodigoAgencia === estado.agencia);
  estado.agencia = agencia ? agencia.CodigoAgencia : "";
  if (agencia) {
    estado.zona = agencia.Zona;
  }
  estado.zona = ZONAS.includes(estado.zona) ? estado.zona : "";
  estado.producto = PRODUCTOS.includes(estado.producto) ? estado.producto : "";
  return estado;
}

/**
 * Arma el enlace a otro estado: el actual con los cambios pedidos, sin los filtros vacíos.
 * @param {object} estado - el estado actual.
 * @param {object} cambios - filtros que cambian; cadena vacía para quitarlos.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el href relativo.
 */
export function enlace(estado, cambios, pagina) {
  const nuevo = { ...estado, panel: "", ayuda: "", ...cambios };
  const parametros = new URLSearchParams();
  for (const filtro of FILTROS) {
    if (nuevo[filtro]) {
      parametros.set(filtro, nuevo[filtro]);
    }
  }
  return `?${parametros.toString()}#${pagina}`;
}

// Lectura de datos.json

/**
 * La semana elegida, con sus días hábiles al corte.
 * @param {object} datos - datos.json.
 * @param {string} clave - clave de la semana, 2026-S39.
 * @returns {object} la fila de semanas más HabilesCorte.
 */
export function leerSemana(datos, clave) {
  const semana = datos.consultas.semanas.find((candidata) => candidata.Clave === clave);
  // Los días hábiles de la semana en curso que ya pasaron son los de los meses hasta el del corte.
  const habilesCorte = datos.consultas.prorrateo
    .filter((parte) => parte.Clave === clave && parte.Mes <= MES_CORTE)
    .reduce((suma, parte) => suma + parte.HabilesSemana, 0);
  return { ...semana, HabilesCorte: semana.EnCurso ? habilesCorte : semana.Habiles };
}

/**
 * La fila de una consulta cubo (avance o solicitudes) para una semana, zona y producto; null es el total.
 * @param {object} datos - datos.json.
 * @param {string} consulta - avance o solicitudes.
 * @param {string} clave - clave de la semana.
 * @param {string} zona - zona, o cadena vacía para toda la red.
 * @param {string} producto - producto, o cadena vacía para todos.
 * @returns {object} la fila.
 * @throws {Error} si no hay exactamente una fila.
 */
export function celda(datos, consulta, clave, zona, producto) {
  const filas = datos.consultas[consulta].filter(
    (fila) => fila.Clave === clave && fila.Zona === (zona || null) && fila.Producto === (producto || null),
  );
  if (filas.length !== 1) {
    throw new Error(`Fila inválida en ${consulta}: ${filas.length} filas para ${clave}, ${zona}, ${producto}`);
  }
  return filas[0];
}

/**
 * El porcentaje de decididas de una cohorte y si ya maduró.
 * @param {object} solicitud - fila de solicitudes.
 * @returns {{decididaPct: number, esMadura: boolean}} la madurez.
 */
export function madurez(solicitud) {
  const decididaPct = solicitud.Ingresadas ? (100 * solicitud.Decididas) / solicitud.Ingresadas : 0;
  return { decididaPct, esMadura: decididaPct >= UMBRAL_MADUREZ };
}

/**
 * Nombre corto de una semana para un titular: S39, o S39 de 2025 fuera de 2026.
 * @param {object} semana - fila de semanas.
 * @returns {string} el nombre.
 */
export function nombreSemana(semana) {
  const corto = `S${String(semana.SemanaIso).padStart(2, "0")}`;
  return semana.AnioIso === 2026 ? corto : `${corto} de ${semana.AnioIso}`;
}

/**
 * Fecha ISO como dd/mm.
 * @param {string} fecha - fecha AAAA-MM-DD.
 * @returns {string} la fecha corta.
 */
export function fechaCorta(fecha) {
  const [, mes, dia] = fecha.split("-");
  return `${dia}/${mes}`;
}

// Formato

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
 * Formatea una varianza con su signo siempre visible.
 * @param {number} valor - la varianza.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la varianza con «+» o «−».
 */
export function conSigno(valor, decimales) {
  const texto = formatear(Math.abs(valor), decimales);
  if (Number(texto.replace(/,/g, "")) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
}

/**
 * Un porcentaje con un decimal.
 * @param {number} valor - el porcentaje.
 * @returns {string} el texto, 87.5 %.
 */
export function porcentaje(valor) {
  return `${formatear(valor, 1)} %`;
}

/**
 * Color de una varianza: verde si mejora, rojo si empeora.
 * @param {number} delta - real menos referencia.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el color de bien o de falla.
 */
export function colorVarianza(delta, colores) {
  return delta >= 0 ? colores.bien : colores.falla;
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
 * Patrón de rayado de la semana en curso, con un id propio por SVG.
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

/**
 * Aviso de cohorte sin madurar, que reemplaza a la comparación con el año anterior.
 * @param {number} decididaPct - porcentaje de decididas de la cohorte.
 * @returns {string} el marcado del aviso.
 */
export function avisoMadurez(decididaPct) {
  return `<span class="aviso-madurez">Cohorte en evaluación: ${formatear(decididaPct, 0)} % decidida</span>`;
}
