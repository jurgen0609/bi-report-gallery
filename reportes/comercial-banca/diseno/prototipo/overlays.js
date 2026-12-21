// Propósito : dibuja los dos overlays: «¿Cómo leer?», con marcadores numerados sobre la página y un panel a la
//             derecha con la misma numeración, y «Origen y cifras de control», con el origen de los datos, las
//             cifras de control y los créditos de las fotos.
// Entradas  : la página activa, datos.json (manifiesto y cuadre) y fotos/fotos.json.
// Salidas   : el marcado de cada overlay en coordenadas del lienzo de 1920x1080.

import { FECHA_CORTE, caja, escapar, formatear } from "./comun.js";

const ZONA_PANEL_AYUDA = { x: 1520, y: 0, w: 400, h: 1080 };
const ZONA_ORIGEN = { x: 272, y: 96, w: 1624, h: 872 };
const LADO_MARCADOR = 28;
const TEXTO_FILTROS =
  "Año y Mes eligen la semana: la última semana cerrada de ese mes. Zona y Agencia valen en las 2 páginas. " +
  "Restablecer filtros vuelve a la vista inicial.";
// Cada entrada lleva el bloque sobre el que va su marcador: su esquina superior izquierda.
const AYUDA = {
  p1: {
    titulo: "¿Cómo leer esta página?",
    entradas: [
      {
        bloque: { x: 272, y: 120 },
        titulo: "Tarjetas",
        texto:
          "La cifra es de la semana elegida. La línea muestra las 12 semanas hasta ella y la punteada, la meta. " +
          "El chip compara con la misma semana del año pasado: verde si mejora, rojo si empeora.",
      },
      {
        bloque: { x: 272, y: 342 },
        titulo: "Productos",
        texto:
          "Cada foto es un producto. Un clic filtra la página por ese producto y otro clic lo quita. La barra es " +
          "su avance contra la meta; la marca, el 100 %.",
      },
      {
        bloque: { x: 272, y: 592 },
        titulo: "Avance por zona",
        texto:
          "Lo desembolsado en la semana contra la meta de cada zona, de menor a mayor; en color, la más lejos. " +
          "Al elegir una zona en el filtro, muestra sus agencias por el mes hasta la fecha.",
      },
      {
        bloque: { x: 1090, y: 592 },
        titulo: "Solicitudes",
        texto:
          `Las solicitudes que entraron en la semana y dónde estaban al ${FECHA_CORTE}. Si menos del 80 % tiene ` +
          "respuesta, las tasas van en gris y no se comparan: todavía pueden cambiar.",
      },
      { bloque: { x: 224, y: 288 }, titulo: "Filtros", texto: TEXTO_FILTROS },
    ],
    cierre: {
      titulo: "Por qué no coinciden las desembolsadas",
      texto:
        "Las tarjetas cuentan lo desembolsado en la semana. Las solicitudes cuentan las que entraron en la semana, " +
        "se desembolsen cuando se desembolsen.",
    },
  },
  p2: {
    titulo: "¿Cómo leer esta página?",
    entradas: [
      {
        bloque: { x: 272, y: 120 },
        titulo: "Semanas",
        texto:
          "Cada columna es una semana: la barra es lo desembolsado, el contorno la meta y la raya el año pasado. " +
          "La semana en curso va rayada, contra su meta hasta el corte. " +
          "El selector de producto cambia solo este gráfico. La semana elegida va sobre fondo gris.",
      },
      {
        bloque: { x: 272, y: 572 },
        titulo: "Equipo",
        texto:
          "Sin agencia, las colocaciones de cada zona a fin de setiembre contra su meta. Con una agencia, sus " +
          "ejecutivos contra la mediana de los de su cartera y zona, del 31/08 al 27/09.",
      },
      {
        bloque: { x: 1499, y: 572 },
        titulo: "Tiempo de respuesta",
        texto:
          "Qué parte de las solicitudes de la semana se respondió en el plazo de su producto. En gris, los " +
          "productos con menos del 80 % de respuestas. Es de toda la red: la zona no lo cambia.",
      },
      { bloque: { x: 224, y: 288 }, titulo: "Filtros", texto: TEXTO_FILTROS },
    ],
    cierre: {
      titulo: "Por qué no hay meta por ejecutivo",
      texto:
        "El plan llega hasta la agencia y el producto. Repartirlo entre ejecutivos inventaría un dato: por eso cada " +
        "uno se compara con sus pares.",
    },
  },
};
// Parámetros de las solicitudes (spec, sección 8): supuestos escritos, no hay serie pública para la banca peruana.
const PARAMETROS_SOLICITUDES = [
  ["Empresas", "82 / 82", "4", "93", "8"],
  ["MYPE", "70 / 64", "7", "90", "2"],
  ["Consumo", "66 / 59", "9", "88", "1"],
  ["Hipotecario", "74 / 74", "12", "80", "15"],
];
const CIFRAS_CONTROL = [
  {
    codigo: "c01",
    nombre: "Meta de la semana del 28/09 al 04/10",
    valor: (v) => `${v("c01_meta_s40")}: ${v("c01_meta_s40_setiembre")} + ${v("c01_meta_s40_octubre")}`,
  },
  {
    codigo: "c02",
    nombre: "Semana del 21 al 27/09 contra su meta",
    valor: (v) => `${v("c02_desembolsos_s39")} de ${v("c02_meta_s39")}: ${v("c02_avance_s39_pct")} %`,
  },
  {
    codigo: "c03",
    nombre: "Semana del 28/09, hasta el corte",
    valor: (v) => `${v("c03_desembolsos_s40")} de ${v("c03_meta_a_la_fecha_s40")}: ${v("c03_avance_s40_pct")} %`,
  },
  {
    codigo: "c04",
    nombre: "Setiembre de 2026",
    valor: (v) => `${v("c04_desembolsos_set_2026")} de ${v("c04_meta_set_2026")}: ${v("c04_avance_set_2026_pct")} %`,
  },
  { codigo: "c05", nombre: "Semana del 21 al 27/09, por zona", valor: (v, rango) => rango("c05_") },
  { codigo: "c06", nombre: "Semana del 21 al 27/09, por producto", valor: (v, rango) => rango("c06_") },
  { codigo: "c07", nombre: "Trece semanas, del 06/07 al 30/09", valor: (v, rango) => rango("c07_") },
  {
    codigo: "c08",
    nombre: "Colocaciones a setiembre",
    valor: (v) =>
      `${v("c08_colocaciones_set_2026")} de ${v("c08_meta_colocaciones_set_2026")}: ${v("c08_avance_colocaciones_pct")} %`,
  },
  {
    codigo: "c09",
    nombre: "Reparto de la meta por semana",
    valor: () => "Las partes de cada mes suman su meta",
    fuera: "Prueba en la base",
  },
  {
    codigo: "c10",
    nombre: "Solicitudes desembolsadas",
    valor: (v) => `${v("c10_desembolsadas_filas")} operaciones`,
  },
  { codigo: "c11", nombre: "Cuentas de las solicitudes", valor: (v) => `${v("c11_ingresadas")} solicitudes` },
  { codigo: "c12", nombre: "Resumen por día", valor: (v) => `${v("c12_dias_respuesta")} días de respuesta` },
  { codigo: "c13", nombre: "Tasas por producto y año", valor: () => "32 tasas dentro de su rango" },
  { codigo: "c14", nombre: "Fechas en orden", valor: () => "0 fechas fuera de orden", fuera: "Prueba en la base" },
  { codigo: "c15", nombre: "Finanzas sin cambios", valor: () => "12 archivos iguales", fuera: "Prueba de datos" },
];

/**
 * Dibuja «¿Cómo leer?»: los marcadores sobre cada bloque y el panel con la misma numeración.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado del overlay, sin el velo.
 */
export function dibujarComoLeer(pagina) {
  const ayuda = AYUDA[pagina];
  const marcadores = ayuda.entradas
    .map((entrada, indice) =>
      caja(
        {
          x: entrada.bloque.x - LADO_MARCADOR / 2,
          y: entrada.bloque.y - LADO_MARCADOR / 2,
          w: LADO_MARCADOR,
          h: LADO_MARCADOR,
        },
        String(indice + 1),
        "marcador sobre",
      ),
    )
    .join("");
  const entradas = ayuda.entradas
    .map(
      (entrada, indice) =>
        `<div class="entrada"><span class="marcador">${indice + 1}</span><div><b>${escapar(entrada.titulo)}</b>` +
        `<p>${escapar(entrada.texto)}</p></div></div>`,
    )
    .join("");
  const contenido =
    `<div class="cabeza-overlay"><h2>${escapar(ayuda.titulo)}</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    '<p class="etq guia">Los números coinciden con los marcadores sobre la página.</p>' +
    `${entradas}<div class="entrada cierre"><div><b>${escapar(ayuda.cierre.titulo)}</b><p>${escapar(ayuda.cierre.texto)}</p></div></div>`;
  return marcadores + caja(ZONA_PANEL_AYUDA, contenido, "overlay lateral");
}

/**
 * Formatea una cifra del manifiesto con los decimales que fija el propio manifiesto.
 * @param {string} texto - el valor del manifiesto.
 * @returns {string} la cifra con coma de miles y punto decimal.
 */
function cifraManifiesto(texto) {
  const decimales = texto.includes(".") ? texto.split(".")[1].length : 0;
  return formatear(Number(texto), decimales);
}

/**
 * Una fila de la tabla de cifras de control: su valor, cuántas cifras tiene el origen y cuántas cuadra el prototipo.
 * @param {object} cifra - definición de la cifra.
 * @param {object} datos - datos.json.
 * @returns {string} la fila.
 */
function filaControl(cifra, datos) {
  const totales = datos.origen.totales;
  const v = (codigo) => cifraManifiesto(totales[codigo]);
  const rango = (prefijo) => {
    const valores = Object.entries(totales)
      .filter(([codigo]) => codigo.startsWith(prefijo) && codigo.endsWith("_pct"))
      .map(([, valor]) => Number(valor));
    return `De ${formatear(Math.min(...valores), 1)} % a ${formatear(Math.max(...valores), 1)} %`;
  };
  const enOrigen = Object.keys(totales).filter((codigo) => codigo.startsWith(`${cifra.codigo}_`)).length;
  const enPrototipo = datos.cuadre.filter((entrada) => entrada.cifra.startsWith(`${cifra.codigo}_`));
  const cuadradas = enPrototipo.filter((entrada) => entrada.cuadra).length;
  let lectura = `<span class="etq">${cifra.fuera ?? "no se muestra"}</span>`;
  let estado = "";
  if (enPrototipo.length) {
    const cuadra = cuadradas === enPrototipo.length;
    lectura = `${cuadradas} de ${enPrototipo.length}`;
    estado = `<span class="chip ${cuadra ? "bien" : "falla"}">${cuadra ? "Cuadra" : "No cuadra"}</span>`;
  }
  return (
    `<tr><td>${escapar(cifra.nombre)}</td><td class="num">${cifra.valor(v, rango)}</td>` +
    `<td class="num">${enOrigen || "sin cifra"}</td><td class="num">${lectura}</td><td>${estado}</td></tr>`
  );
}

/**
 * Dibuja «Origen y cifras de control».
 * @param {object} datos - datos.json.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {string} el marcado del overlay, sin el velo.
 */
export function dibujarOrigen(datos, fotos) {
  const filas = CIFRAS_CONTROL.map((cifra) => filaControl(cifra, datos)).join("");
  const parametros = PARAMETROS_SOLICITUDES.map(
    (fila) => `<tr>${fila.map((valor, indice) => `<td${indice ? ' class="num"' : ""}>${valor}</td>`).join("")}</tr>`,
  ).join("");
  const creditos = fotos.fotos
    .map(
      (foto) =>
        `<li><b>${escapar(foto.categoria)}</b>: ${escapar(foto.credito)}, licencia CC ${escapar(foto.licencia.toUpperCase())}. ${escapar(foto.origen)}</li>`,
    )
    .join("");
  const cuadradas = datos.cuadre.filter((entrada) => entrada.cuadra).length;
  const contenido =
    '<div class="cabeza-overlay"><h2>Origen y cifras de control</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>' +
    '<div class="origen"><div>' +
    "<h3>De dónde salen los datos</h3><p>Plenabank es un banco ficticio y todas sus cifras son datos de ejemplo. Un " +
    "programa las arma siempre igual, a la escala del agregado «Empresas Bancarias» del BCRP (Fuente: BCRP). Ninguna " +
    "cifra es de un banco real.</p>" +
    "<h3>Cómo avanzan las solicitudes</h3><p>No hay una serie pública para la banca peruana: las tasas son supuestos " +
    "escritos. Los estados siguen las categorías públicas de préstamos de Estados Unidos (HMDA).</p>" +
    '<table><thead><tr><th>Producto</th><th class="num">Aprobadas 2025 / 2026, %</th><th class="num">Se retiran, %</th>' +
    `<th class="num">Se desembolsan, %</th><th class="num">Plazo, días</th></tr></thead><tbody>${parametros}</tbody></table>` +
    `<h3>Corte</h3><p>Desembolsos desde el 02/01/2025 y solicitudes desde el 02/12/2024, con corte al ${FECHA_CORTE}.</p>` +
    `<h3>Fotos</h3><ul class="creditos">${creditos}</ul></div>` +
    "<div><h3>Cifras de control</h3>" +
    `<p>El programa de origen, la base de datos y el reporte tienen que dar lo mismo, sin tolerancia. Este prototipo ` +
    `lee ${datos.cuadre.length} cifras y cuadra ${cuadradas}.</p>` +
    '<table><thead><tr><th>Cifra</th><th class="num">Valor</th><th class="num">En el origen</th>' +
    `<th class="num">En el prototipo</th><th>Estado</th></tr></thead><tbody>${filas}</tbody></table></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal superficie");
}
