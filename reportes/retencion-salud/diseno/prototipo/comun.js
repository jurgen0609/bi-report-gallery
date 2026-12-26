// Propósito : reúne lo que comparten las páginas del prototipo: el estado de la URL (cierre, servicio, grupo, lista
//             abierta y ayuda), la lectura de datos.json, el formato de cifras y piezas de marcado.
// Entradas  : los parámetros de la URL, las filas de datos.json y los colores de los tokens del reporte.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
// Un empate como 0.175 llega con error de punto flotante: redondear antes a 6 decimales lo deja en un solo lado.
const DECIMALES_ESTABLES = 6;
// Desde 100 el decimal no aporta: la cifra va entera.
const DESDE_SIN_DECIMALES = 100;
const MIL = 1000;
const MILLON = 1000000;
export const CIERRE_INICIAL = 202609;
const PRIMER_CIERRE = 202501;
export const HOSPITAL = "Hospital";
// Mínimos de la spec, sección 5: por debajo se muestra el conteo y no se concluye.
export const MINIMO = { dotacion: 30, ingresos: 20, salidas: 10, cubiertas: 10 };
export const SIN_CONCLUSION = "Grupo chico: no se concluye";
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
// Cómo se nombra a cada grupo; el índice 0 es el personal completo.
export const PERSONAL = [
  { singular: "persona", plural: "personas", tantos: "tantas" },
  { singular: "enfermera", plural: "enfermeras", tantos: "tantas" },
  { singular: "técnico", plural: "técnicos", tantos: "tantos" },
];
// La lista abierta se pide con la clave del filtro; el chrome la nombra con su etiqueta.
export const PANELES = { Año: "anio", Mes: "mes", Servicio: "servicio", Grupo: "grupo" };
const FILTROS = ["cierre", "servicio", "grupo", "panel", "ayuda"];
const AYUDAS = ["leer"];
// Qué dice cada color sin depender de él: un visto si mejora y un signo de admiración si empeora.
const TRAZOS_ESTADO = { bien: "M5 12.5l4.5 4.5L19 7.5", falla: "M12 4v10M12 19v.5" };

/**
 * Lee los colores del modo claro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del reporte.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.claro).map(([rol, token]) => [rol, token.$value]));
}

// Lectura de datos.json

/**
 * Lee un archivo JSON relativo a la página.
 * @param {string} ruta - ruta relativa.
 * @returns {Promise<object>} el contenido.
 * @throws {Error} si la respuesta no es correcta.
 */
export async function leerJson(ruta) {
  const respuesta = await fetch(ruta);
  if (!respuesta.ok) {
    throw new Error(`No se pudo leer ${ruta}: código ${respuesta.status}`);
  }
  return respuesta.json();
}

/**
 * La clave de una celda; un servicio o un grupo en 0 es el total.
 * @param {number} cierre - AAAAMM.
 * @param {number} servicio - clave del servicio.
 * @param {number} grupo - clave del grupo.
 * @returns {string} la clave.
 */
function armarClave(cierre, servicio, grupo) {
  return `${cierre}-${servicio}-${grupo}`;
}

/**
 * Parte una lista escrita como texto.
 * @param {string} texto - números separados por comas.
 * @returns {number[]} los números.
 */
function partirLista(texto) {
  return texto.split(",").map(Number);
}

/**
 * Prepara datos.json: cada celda por su clave, con sus listas en números.
 * @param {object} contenido - datos.json.
 * @returns {{celdas: Map<string, object>, servicios: object[], motivos: object[], contratos: object[]}} lo que usan
 *   las páginas.
 */
export function indexarDatos(contenido) {
  const { celdas, servicios, motivos, contratos } = contenido.consultas;
  const indice = new Map(
    celdas.map((fila) => [
      armarClave(fila.Cierre, fila.IdServicio ?? 0, fila.IdGrupo ?? 0),
      {
        ...fila,
        Motivos: partirLista(fila.Motivos),
        Tramos: partirLista(fila.Tramos),
        Siguen: partirLista(fila.Siguen),
        Vencen: partirLista(fila.Vencen),
      },
    ]),
  );
  return { celdas: indice, servicios, motivos, contratos };
}

/**
 * Los indicadores de un cierre, un servicio y un grupo.
 * @param {object} datos - de indexarDatos.
 * @param {{cierre: number, servicio: number, grupo: number}} estado - qué se lee.
 * @returns {object} la celda.
 * @throws {Error} si la celda no existe.
 */
export function leerCelda(datos, { cierre, servicio, grupo }) {
  const celda = datos.celdas.get(armarClave(cierre, servicio, grupo));
  if (!celda) {
    throw new Error(`Celda inexistente: ${armarClave(cierre, servicio, grupo)}`);
  }
  return celda;
}

/**
 * La celda del estado y la del año anterior.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - qué se lee.
 * @returns {{actual: object, previa: object}} las 2 celdas.
 */
export function leerPar(datos, estado) {
  return { actual: leerCelda(datos, estado), previa: leerCelda(datos, { ...estado, cierre: estado.cierre - 100 }) };
}

/**
 * Corre un cierre hacia atrás.
 * @param {number} cierre - AAAAMM.
 * @param {number} meses - cuántos meses.
 * @returns {number} el cierre anterior.
 */
export function restarMeses(cierre, meses) {
  const total = Math.floor(cierre / 100) * 12 + (cierre % 100) - 1 - meses;
  return Math.floor(total / 12) * 100 + (total % 12) + 1;
}

/**
 * Los cierres que se pueden elegir: desde enero de 2025, el primero con su año anterior completo.
 * @param {object} datos - de indexarDatos.
 * @returns {number[]} los cierres, del más antiguo al de corte.
 */
export function cierresElegibles(datos) {
  const cierres = new Set([...datos.celdas.values()].map((celda) => celda.Cierre));
  return [...cierres].filter((cierre) => cierre >= PRIMER_CIERRE).sort((a, b) => a - b);
}

/**
 * El nombre de un servicio.
 * @param {object} datos - de indexarDatos.
 * @param {number} servicio - clave del servicio; 0 es el hospital.
 * @returns {string} el nombre.
 */
export function nombrarServicio(datos, servicio) {
  return servicio ? datos.servicios.find((fila) => fila.IdServicio === servicio).NombreServicio : HOSPITAL;
}

// Estado en la URL

/**
 * Lee el estado de la URL y lo corrige contra los datos: lo que no existe vuelve a su valor inicial.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - de indexarDatos.
 * @returns {{cierre: number, servicio: number, grupo: number, panel: string, ayuda: string}} el estado; 0 o cadena
 *   vacía en lo que no se eligió.
 */
export function leerEstado(parametros, datos) {
  const elegir = (nombre, validos, inicial) => {
    const pedido = Number(parametros.get(nombre));
    return validos.includes(pedido) ? pedido : inicial;
  };
  const panel = parametros.get("panel") ?? "";
  const ayuda = parametros.get("ayuda") ?? "";
  return {
    cierre: elegir("cierre", cierresElegibles(datos), CIERRE_INICIAL),
    servicio: elegir(
      "servicio",
      datos.servicios.map((fila) => fila.IdServicio),
      0,
    ),
    grupo: elegir("grupo", [1, 2], 0),
    panel: Object.values(PANELES).includes(panel) ? panel : "",
    ayuda: AYUDAS.includes(ayuda) ? ayuda : "",
  };
}

/**
 * Arma el enlace a otro estado: el actual con los cambios pedidos, sin lo vacío ni el cierre inicial.
 * @param {object} estado - el estado actual.
 * @param {object} cambios - lo que cambia; 0 o cadena vacía para quitarlo.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el href relativo.
 */
export function enlace(estado, cambios, pagina) {
  const nuevo = { ...estado, panel: "", ayuda: "", ...cambios };
  const parametros = new URLSearchParams();
  for (const filtro of FILTROS) {
    const valor = filtro === "cierre" && nuevo.cierre === CIERRE_INICIAL ? "" : nuevo[filtro];
    if (valor) {
      parametros.set(filtro, String(valor));
    }
  }
  const consulta = parametros.toString();
  return `${consulta ? `?${consulta}` : "?"}#${pagina}`;
}

// Formato de cifras

/**
 * Escribe un número con los decimales pedidos.
 * @param {number} valor - la cifra.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la cifra con coma de miles, punto decimal y menos tipográfico.
 */
function escribirNumero(valor, decimales) {
  const texto = Number(Math.abs(valor).toFixed(DECIMALES_ESTABLES)).toLocaleString(FORMATO, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return valor < 0 && leerNumero(texto) !== 0 ? MENOS + texto : texto;
}

/**
 * El tamaño de una cifra ya escrita, sin su signo.
 * @param {string} texto - la cifra escrita.
 * @returns {number} su valor absoluto.
 */
function leerNumero(texto) {
  return Number(texto.replace(/[,−+]/g, ""));
}

/**
 * Formatea una medida: un decimal si es menor que 100 y ninguno desde 100, sin contar el signo.
 * @param {number} valor - la cifra.
 * @returns {string} la cifra; 99.96 se escribe «100».
 */
export function formatear(valor) {
  const conDecimal = escribirNumero(valor, 1);
  return leerNumero(conDecimal) < DESDE_SIN_DECIMALES ? conDecimal : escribirNumero(valor, 0);
}

/**
 * Pone el signo a una cifra escrita, salvo que redondee a cero.
 * @param {number} valor - la diferencia.
 * @param {string} texto - su tamaño ya escrito.
 * @returns {string} la diferencia con «+» o «−».
 */
function poner(valor, texto) {
  if (leerNumero(texto) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
}

/**
 * Formatea la diferencia de una medida con su signo.
 * @param {number} valor - la diferencia.
 * @returns {string} la diferencia con «+» o «−».
 */
export function conSigno(valor) {
  return poner(valor, formatear(Math.abs(valor)));
}

/**
 * Formatea una diferencia de personas, sin decimales.
 * @param {number} valor - la diferencia.
 * @returns {string} la diferencia con «+» o «−».
 */
export function enteroConSigno(valor) {
  return poner(valor, escribirNumero(Math.abs(valor), 0));
}

/**
 * Escribe un monto en M desde un millón y en K por debajo.
 * @param {number} monto - soles, sin signo.
 * @returns {{cifra: string, unidad: string}} la cifra y su unidad.
 */
export function escribirSoles(monto) {
  const miles = formatear(monto / MIL);
  return leerNumero(miles) >= MIL ? { cifra: formatear(monto / MILLON), unidad: "M" } : { cifra: miles, unidad: "K" };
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
 * Un cierre dentro de una frase.
 * @param {number} cierre - AAAAMM.
 * @returns {string} «setiembre de 2026».
 */
export function nombrarCierre(cierre) {
  return `${MESES[(cierre % 100) - 1]} de ${Math.floor(cierre / 100)}`;
}

/**
 * Los 12 meses que terminan en un cierre.
 * @param {number} cierre - AAAAMM.
 * @returns {string} «octubre de 2025 a setiembre de 2026».
 */
export function nombrarVentana(cierre) {
  return `${nombrarCierre(restarMeses(cierre, 11))} a ${nombrarCierre(cierre)}`;
}

/**
 * El último día de un cierre.
 * @param {number} cierre - AAAAMM.
 * @returns {string} «30/09/2026».
 */
export function fecharCierre(cierre) {
  const anio = Math.floor(cierre / 100);
  const mes = cierre % 100;
  const dia = new Date(Date.UTC(anio, mes, 0)).getUTCDate();
  return `${dia}/${String(mes).padStart(2, "0")}/${anio}`;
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
 * Chip de la diferencia con el año pasado, donde subir siempre empeora: salidas, rotación, días y costo.
 * @param {string} texto - la diferencia escrita con su signo.
 * @param {string} [unidad] - lo que sigue a la cifra, como « puntos».
 * @returns {string} el marcado del chip.
 */
export function chip(texto, unidad = "") {
  if (!/[+−]/.test(texto)) {
    return '<span class="chip neutro">Igual que el año pasado</span>';
  }
  const estado = texto.startsWith("+") ? "falla" : "bien";
  const simbolo = `<svg class="marca-estado" viewBox="0 0 24 24" role="img" aria-label="${estado === "bien" ? "Mejora" : "Empeora"}"><path d="${TRAZOS_ESTADO[estado]}"/></svg>`;
  return `<span class="chip ${estado}">${simbolo}${escapar(`${texto}${unidad} vs año pasado`)}</span>`;
}

/**
 * El encabezado de un bloque: título, subtítulo y, a la derecha, su leyenda.
 * @param {string} titulo - título del bloque.
 * @param {{texto: string, esLectura?: boolean}} subtitulo - el texto y si concluye algo o solo guía.
 * @param {string[][]} [claves] - clase de la muestra y texto de cada entrada de la leyenda.
 * @returns {string} el marcado.
 */
export function encabezado(titulo, subtitulo, claves = []) {
  const leyenda = claves
    .map(([muestra, texto]) => `<span class="clave"><i class="muestra ${muestra}"></i>${escapar(texto)}</span>`)
    .join("");
  return (
    `<div class="fila-titulo"><h2>${escapar(titulo)}</h2><div class="leyenda">${leyenda}</div></div>` +
    `<p class="sub"${subtitulo.esLectura ? " data-prosa" : ""}>${escapar(subtitulo.texto)}</p>`
  );
}
