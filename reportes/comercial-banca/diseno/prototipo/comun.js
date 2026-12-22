// Propósito : reúne lo que comparten las páginas del prototipo: estado de los filtros en la URL, la semana que
//             eligen Año y Mes, lectura de datos.json por semana, zona y producto, formato de cifras, regla de
//             madurez, textos en lenguaje llano y piezas de marcado.
// Entradas  : la URL de la página y las filas de datos.json.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal, como la spec; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
const DESDE_SIN_DECIMALES = 100;
// Una cifra se redondea antes a estos decimales: un empate no depende del error de punto flotante.
const DECIMALES_ESTABLES = 6;
export const FECHA_CORTE = "30/09/2026";
export const MES_CORTE = 202609;
export const ANIO_INICIAL = 2026;
export const MES_INICIAL = 9;
// Cuántas semanas cerradas muestran la minigráfica y la tendencia, contando la elegida.
export const SEMANAS_SERIE = 12;
// Regla de madurez: unas solicitudes con menos de este porcentaje con respuesta no se comparan con el año anterior.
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
const FILTROS = ["anio", "mes", "zona", "producto", "agencia", "tprod", "panel", "ayuda"];

/**
 * Lee los colores del modo claro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json compuestos del reporte.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.claro).map(([rol, token]) => [rol, token.$value]));
}

// Semanas que eligen Año y Mes

/**
 * Las semanas del prototipo de un año, en orden.
 * @param {object} datos - datos.json.
 * @param {number} anio - año ISO.
 * @returns {object[]} las filas de semanas.
 */
function semanasDelAnio(datos, anio) {
  return datos.consultas.semanas.filter((semana) => semana.AnioIso === anio).sort((a, b) => a.SemanaIso - b.SemanaIso);
}

/**
 * Los meses que se pueden elegir: los que cierran con una semana que tiene sus semanas previas en los datos.
 * @param {object} datos - datos.json.
 * @returns {{anio: number, mes: number, clave: string}[]} un mes por fila, del más antiguo al más reciente.
 */
export function mesesElegibles(datos) {
  return datos.consultas.semanas
    .filter((semana) => semana.EsCierreMes)
    .filter((semana) => {
      const previas = semanasDelAnio(datos, semana.AnioIso).filter(
        (otra) => otra.SemanaIso < semana.SemanaIso && !otra.EnCurso,
      );
      return previas.length >= SEMANAS_SERIE - 1;
    })
    .map((semana) => ({ anio: semana.AnioIso, mes: semana.Mes % 100, clave: semana.Clave }))
    .sort((a, b) => a.anio - b.anio || a.mes - b.mes);
}

// Estado en la URL

/**
 * Lee el estado de los filtros de la URL y lo corrige contra los datos: un año o mes sin semana de cierre vuelve
 * al último mes de ese año (o al inicial), y una agencia fija su zona.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - datos.json.
 * @returns {object} el estado, con la clave de la semana elegida en «semana» y cadena vacía en lo que no se eligió.
 */
export function leerEstado(parametros, datos) {
  const estado = Object.fromEntries(FILTROS.map((filtro) => [filtro, parametros.get(filtro) ?? ""]));
  const meses = mesesElegibles(datos);
  const anio = Number(estado.anio) || ANIO_INICIAL;
  const delAnio = meses.filter((mes) => mes.anio === anio);
  const candidatos = delAnio.length ? delAnio : meses.filter((mes) => mes.anio === ANIO_INICIAL);
  const pedido = Number(estado.mes) || MES_INICIAL;
  const elegido = candidatos.find((mes) => mes.mes === pedido) ?? candidatos[candidatos.length - 1];
  estado.anio = String(elegido.anio);
  estado.mes = String(elegido.mes);
  estado.semana = elegido.clave;
  const agencia = datos.consultas.agencias.find((candidata) => candidata.CodigoAgencia === estado.agencia);
  estado.agencia = agencia ? agencia.CodigoAgencia : "";
  if (agencia) {
    estado.zona = agencia.Zona;
  }
  estado.zona = ZONAS.includes(estado.zona) ? estado.zona : "";
  estado.producto = PRODUCTOS.includes(estado.producto) ? estado.producto : "";
  estado.tprod = PRODUCTOS.includes(estado.tprod) ? estado.tprod : "";
  return estado;
}

/**
 * Arma el enlace a otro estado: el actual con los cambios pedidos, sin los filtros vacíos ni los iniciales.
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
 * Las semanas cerradas que terminan en la elegida, de la más antigua a la elegida.
 * @param {object} datos - datos.json.
 * @param {object} semana - la semana elegida.
 * @returns {object[]} hasta SEMANAS_SERIE filas de semanas.
 */
export function semanasHasta(datos, semana) {
  const previas = semanasDelAnio(datos, semana.AnioIso).filter(
    (otra) => otra.SemanaIso <= semana.SemanaIso && !otra.EnCurso,
  );
  return previas.slice(-SEMANAS_SERIE);
}

/**
 * La semana en curso al corte, si sigue a la elegida.
 * @param {object} datos - datos.json.
 * @param {object} semana - la semana elegida.
 * @returns {object|null} la fila de la semana en curso, o null.
 */
export function semanaEnCurso(datos, semana) {
  const siguiente = datos.consultas.semanas.find(
    (otra) => otra.AnioIso === semana.AnioIso && otra.SemanaIso === semana.SemanaIso + 1 && otra.EnCurso,
  );
  return siguiente ? leerSemana(datos, siguiente.Clave) : null;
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
 * Dice si una fila quedó bajo su meta, tal como se lee su avance: 99.96 % se muestra como 100 % y no está bajo ella.
 * @param {object} fila - fila de avance, con AvancePct.
 * @returns {boolean} verdadero si el avance escrito es menor que 100 %.
 */
export function estaBajoMeta(fila) {
  return leerNumero(escribirNumero(fila.AvancePct, 1)) < 100;
}

/**
 * El porcentaje de solicitudes con respuesta del banco y si ya se pueden comparar.
 * @param {object} solicitud - fila de solicitudes.
 * @returns {{decididaPct: number, esMadura: boolean}} la madurez.
 */
export function madurez(solicitud) {
  const decididaPct = solicitud.Ingresadas ? (100 * solicitud.Decididas) / solicitud.Ingresadas : 0;
  return { decididaPct, esMadura: decididaPct >= UMBRAL_MADUREZ };
}

// Fechas en lenguaje llano

/**
 * Fecha ISO como dd/mm.
 * @param {string} fecha - fecha AAAA-MM-DD.
 * @returns {string} la fecha corta.
 */
export function fechaCorta(fecha) {
  const [, mes, dia] = fecha.split("-");
  return `${dia}/${mes}`;
}

/**
 * Una fecha ISO como día, mes y año: «27/09/2026».
 * @param {string} fecha - fecha AAAA-MM-DD.
 * @returns {string} la fecha.
 */
export function fechaCompleta(fecha) {
  return `${fechaCorta(fecha)}/${fecha.slice(0, 4)}`;
}

/**
 * El rango de una semana con el mes escrito: «21 al 27 de setiembre» o «27 de julio al 2 de agosto».
 * @param {object} semana - fila de semanas.
 * @returns {string} el rango.
 */
export function rangoSemana(semana) {
  const [, mesInicio, diaInicio] = semana.Inicio.split("-").map(Number);
  const [, mesFin, diaFin] = semana.Fin.split("-").map(Number);
  if (mesInicio === mesFin) {
    return `${diaInicio} al ${diaFin} de ${MESES[mesFin - 1]}`;
  }
  return `${diaInicio} de ${MESES[mesInicio - 1]} al ${diaFin} de ${MESES[mesFin - 1]}`;
}

/**
 * El nombre del mes de una semana.
 * @param {object} semana - fila de semanas.
 * @returns {string} el mes en minúscula.
 */
export function nombreMes(semana) {
  return MESES[(semana.Mes % 100) - 1];
}

// Formato

/**
 * El tamaño de una cifra ya escrita, sin su signo.
 * @param {string} texto - la cifra escrita.
 * @returns {number} su valor absoluto.
 */
function leerNumero(texto) {
  return Number(texto.replace(/[,−]/g, ""));
}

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
 * Formatea una cifra del reporte: un decimal si es menor que 100 y ninguno desde 100, sin contar el signo.
 * @param {number} valor - la cifra.
 * @returns {string} la cifra; 99.96 se escribe «100».
 */
export function formatear(valor) {
  const conDecimal = escribirNumero(valor, 1);
  return leerNumero(conDecimal) < DESDE_SIN_DECIMALES ? conDecimal : escribirNumero(valor, 0);
}

/**
 * Formatea una cuenta, que no lleva decimales: operaciones o solicitudes.
 * @param {number} valor - la cuenta.
 * @returns {string} la cifra con coma de miles.
 */
export function entero(valor) {
  return escribirNumero(valor, 0);
}

/**
 * Formatea una diferencia con su signo siempre visible, salvo que redondee a cero.
 * @param {number} valor - la diferencia.
 * @returns {string} la diferencia con «+» o «−».
 */
export function conSigno(valor) {
  const texto = formatear(Math.abs(valor));
  if (leerNumero(texto) === 0) {
    return texto;
  }
  return (valor > 0 ? "+" : MENOS) + texto;
}

/**
 * Dice si una cifra se lee como cero.
 * @param {number} valor - la cifra.
 * @returns {boolean} verdadero si redondea a 0.0.
 */
export function esCero(valor) {
  return leerNumero(formatear(valor)) === 0;
}

/**
 * Un porcentaje, con los decimales de su tamaño.
 * @param {number} valor - el porcentaje.
 * @returns {string} el texto, 87.5 % o 105 %.
 */
export function porcentaje(valor) {
  return `${formatear(valor)} %`;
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
 * Chip de comparación con el mismo período del año pasado: símbolo, signo, cifra y su color de bien o de falla.
 * @param {number} delta - la variación; positiva es mejor.
 * @param {string} resto - lo que sigue a la cifra: la unidad y la comparación.
 * @returns {string} el marcado del chip.
 */
export function chipVarianza(delta, resto) {
  // Una variación que redondea a cero no mejora ni empeora: va sin símbolo ni color, y no se cuenta como diferencia.
  if (esCero(delta)) {
    return '<span class="chip neutro">Igual que el año pasado</span>';
  }
  const estado = delta > 0 ? "bien" : "falla";
  const simbolo = delta > 0 ? "▲" : "▼";
  return `<span class="chip ${estado}">${simbolo} ${conSigno(delta)} ${escapar(resto)}</span>`;
}

/**
 * Aviso de unas solicitudes que todavía no se comparan.
 * @param {number} decididaPct - porcentaje con respuesta del banco.
 * @returns {string} el marcado del aviso.
 */
export function avisoMadurez(decididaPct) {
  return `<span class="aviso-madurez">Aún en evaluación: ${porcentaje(decididaPct)} con respuesta</span>`;
}

/**
 * Patrón de rayado de la semana en curso, con un id propio por SVG.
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
 * Minigráfica de línea, con la meta punteada si la hay; la escala es propia de la tarjeta.
 * @param {number[]} serie - valores de la más antigua a la elegida.
 * @param {(number|null)[]} guia - meta de cada semana, o vacía.
 * @param {{ancho: number, alto: number}} medida - tamaño del dibujo.
 * @returns {string} el SVG.
 */
export function chispa(serie, guia, medida) {
  const conGuia = guia.filter((valor) => valor !== null);
  const todos = serie.concat(conGuia);
  const minimo = Math.min(...todos) * 0.96;
  const maximo = Math.max(...todos) * 1.02;
  const rango = maximo - minimo || 1;
  const punto = (valor, indice, total) =>
    `${((indice * medida.ancho) / Math.max(total - 1, 1)).toFixed(1)},${(medida.alto - ((valor - minimo) / rango) * medida.alto).toFixed(1)}`;
  const linea = (valores) => valores.map((valor, indice) => punto(valor, indice, valores.length)).join(" ");
  const meta = conGuia.length === guia.length && guia.length ? `<polyline class="guia" points="${linea(guia)}"/>` : "";
  const [x, y] = punto(serie[serie.length - 1], serie.length - 1, serie.length).split(",");
  return (
    `<svg class="chispa" width="${medida.ancho + 8}" height="${medida.alto + 8}" viewBox="-4 -4 ${medida.ancho + 8} ${medida.alto + 8}" aria-hidden="true">` +
    `${meta}<polyline points="${linea(serie)}"/><circle cx="${x}" cy="${y}" r="3.5"/></svg>`
  );
}
