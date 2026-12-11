// Propósito : dibuja los dos overlays del reporte: «¿Cómo leer?» (notación, semana ISO, metas, cohortes, madurez
//             y estados) y «Origen y cifras de control» (semilla, parámetros del embudo y C1 a C15).
// Entradas  : datos.json (cuadre y origen) y los colores de los tokens.
// Salidas   : el marcado de cada overlay, en coordenadas del lienzo de 1920x1080.

import { FECHA_CORTE, UMBRAL_MADUREZ, caja, escapar, formatear } from "./comun.js";

const ZONA_LEER = { x: 1176, y: 96, w: 744, h: 984 };
const ZONA_ORIGEN = { x: 200, y: 120, w: 1520, h: 900 };
const SECCIONES_LEER = [
  {
    titulo: "Notación",
    texto:
      "Real en sólido, meta en contorno y año anterior en raya azul clara. La semana en curso va rayada. Verde y rojo " +
      "solo en las varianzas, que llevan además su signo: la página se lee también sin color.",
  },
  {
    titulo: "Semana ISO",
    texto:
      "De lunes a domingo; la S01 es la que contiene el primer jueves del año. La S40 de 2026 va del 28/09 al 04/10. " +
      "La S01 de 2025 es parcial: los desembolsos empiezan el 02/01/2025, así que la S01 de 2026 va sin ΔPY. 2025 no tiene meta.",
  },
  {
    titulo: "Meta de la semana y meta a la fecha",
    texto:
      "El plan es mensual. La meta de una semana es la de cada mes que toca repartida por sus días hábiles: S40 = " +
      "1,748.57 × 3/22 + 1,794.93 × 2/21 = 409.4. La semana en curso se mide contra su meta a la fecha (238.4 al " +
      `${FECHA_CORTE}) y contra los mismos días de su semana del año anterior.`,
  },
  {
    titulo: "Mes a la fecha",
    texto:
      "Es el mes del último día hábil de la semana, hasta ese día: la S39 mide setiembre al 25/09; la S31, que termina " +
      "el domingo 02/08, mide julio completo.",
  },
  {
    titulo: "Cohorte de ingreso contra fecha de desembolso",
    texto:
      "Las solicitudes se cuentan por la semana en que ingresaron, con su estado al corte. Los desembolsos, por la " +
      "fecha en que se pagaron. Por eso las desembolsadas del embudo no son las operaciones de la tarjeta de la semana.",
  },
  {
    titulo: `Cohortes sin madurar: menos de ${UMBRAL_MADUREZ} % decidida`,
    texto:
      "Una cohorte reciente tiene muchas solicitudes en evaluación, y las que ya se decidieron son las rápidas: su " +
      `aprobación y su tiempo de respuesta salen mejores de lo que serán. Con menos de ${UMBRAL_MADUREZ} % decidida, ` +
      "la tasa va atenuada, con el porcentaje decidido y sin ΔPY.",
  },
  {
    titulo: "Los seis estados de una solicitud al corte",
    texto:
      "Desembolsada, aprobada sin desembolso, aprobada por desembolsar al corte, rechazada, desistida en evaluación y " +
      "en evaluación al corte. Decididas son las aprobadas más las rechazadas. La aprobación es aprobadas sobre " +
      "decididas; la conversión, desembolsadas sobre desembolsadas más aprobadas sin desembolso.",
  },
  {
    titulo: "Ranking de agencias por el mes a la fecha",
    texto:
      "Una sola operación de Empresas de cerca de 1 M mueve la semana de una agencia: en la S39 van de 14.9 % a 544.1 %. " +
      "Las agencias se ordenan por el mes a la fecha, con la semana como punto; las zonas, por la semana.",
  },
  {
    titulo: "Ejecutivos sin meta propia",
    texto:
      "El plan no baja a ejecutivo. Cada ejecutivo se compara con la mediana de los de su misma cartera (Empresa, " +
      "Pyme o Personas) en su zona, en las 4 semanas cerradas de S36 a S39. Nunca contra una meta repartida.",
  },
];
// Parámetros del embudo (spec, sección 8): supuestos escritos, no hay serie pública del embudo de la banca peruana.
const PARAMETROS_EMBUDO = [
  ["Empresas", "82 / 82", "4", "93", "8"],
  ["MYPE", "70 / 64", "7", "90", "2"],
  ["Consumo", "66 / 59", "9", "88", "1"],
  ["Hipotecario", "74 / 74", "12", "80", "15"],
];
const CIFRAS_CONTROL = [
  {
    codigo: "c01",
    nombre: "C1 Meta de la S40",
    tipo: "exacta",
    valor: (v) => `${v("c01_meta_s40")}: ${v("c01_meta_s40_setiembre")} + ${v("c01_meta_s40_octubre")}`,
  },
  {
    codigo: "c02",
    nombre: "C2 S39 contra meta",
    tipo: "exacta",
    valor: (v) =>
      `${v("c02_desembolsos_s39")} de ${v("c02_meta_s39")}: ${v("c02_avance_s39_pct")} %; ΔPY ${v("c02_variacion_py_s39_pct")} %`,
  },
  {
    codigo: "c03",
    nombre: "C3 S40 al corte",
    tipo: "exacta",
    valor: (v) => `${v("c03_desembolsos_s40")} de ${v("c03_meta_a_la_fecha_s40")}: ${v("c03_avance_s40_pct")} %`,
  },
  {
    codigo: "c04",
    nombre: "C4 Setiembre de 2026",
    tipo: "exacta",
    valor: (v) => `${v("c04_desembolsos_set_2026")} de ${v("c04_meta_set_2026")}: ${v("c04_avance_set_2026_pct")} %`,
  },
  { codigo: "c05", nombre: "C5 Avance de la S39 por zona", tipo: "exacta", valor: (v, rango) => rango("c05_") },
  { codigo: "c06", nombre: "C6 Avance de la S39 por producto", tipo: "exacta", valor: (v, rango) => rango("c06_") },
  { codigo: "c07", nombre: "C7 Trece semanas, S28 a S40", tipo: "exacta", valor: (v, rango) => rango("c07_") },
  {
    codigo: "c08",
    nombre: "C8 Colocaciones a setiembre",
    tipo: "exacta",
    valor: (v) =>
      `${v("c08_colocaciones_set_2026")} de ${v("c08_meta_colocaciones_set_2026")}: ${v("c08_avance_colocaciones_pct")} %`,
  },
  {
    codigo: "c09",
    nombre: "C9 Prorrateo semanal",
    tipo: "igualdad",
    valor: () => "Las partes de cada mes suman su meta",
    fuera: "Prueba de dbt",
  },
  {
    codigo: "c10",
    nombre: "C10 Desembolsadas",
    tipo: "igualdad",
    valor: (v) => `${v("c10_desembolsadas_filas")} filas, ${v("c10_desembolsadas_monto")} M`,
  },
  {
    codigo: "c11",
    nombre: "C11 Identidades del embudo",
    tipo: "igualdad",
    valor: (v) => `${v("c11_ingresadas")} ingresadas`,
  },
  {
    codigo: "c12",
    nombre: "C12 Agregado diario",
    tipo: "igualdad",
    valor: (v) => `${v("c12_dias_respuesta")} días de respuesta`,
  },
  { codigo: "c13", nombre: "C13 Embudo por producto y año", tipo: "rango", valor: () => "32 tasas dentro de su rango" },
  {
    codigo: "c14",
    nombre: "C14 Fechas",
    tipo: "igualdad",
    valor: (v) => `${v("c14_fechas_invalidas")} fechas inválidas`,
    fuera: "Prueba de dbt",
  },
  {
    codigo: "c15",
    nombre: "C15 Finanzas intacta",
    tipo: "igualdad",
    valor: () => "12 Parquet con el sha256 de a675fea",
    fuera: "Gate de datos",
  },
];

/**
 * Dibuja el overlay «¿Cómo leer?» como un panel lateral.
 * @returns {string} el marcado del overlay.
 */
export function dibujarComoLeer() {
  const secciones = SECCIONES_LEER.map(
    (seccion) => `<h3>${escapar(seccion.titulo)}</h3><p>${escapar(seccion.texto)}</p>`,
  ).join("");
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Cómo leer este reporte</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>${secciones}`;
  return caja(ZONA_LEER, contenido, "overlay lateral");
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
 * Una fila de la tabla de cifras de control: su valor, cuántas cifras tiene en Python y cuántas cuadra el reporte.
 * @param {object} cifra - definición de la cifra.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la fila.
 */
function filaControl(cifra, datos, colores) {
  const totales = datos.origen.totales;
  const v = (codigo) => cifraManifiesto(totales[codigo]);
  const rango = (prefijo) => {
    const valores = Object.entries(totales)
      .filter(([codigo]) => codigo.startsWith(prefijo) && codigo.endsWith("_pct"))
      .map(([, valor]) => Number(valor));
    return `De ${formatear(Math.min(...valores), 1)} % a ${formatear(Math.max(...valores), 1)} %`;
  };
  const enPython = Object.keys(totales).filter((codigo) => codigo.startsWith(`${cifra.codigo}_`)).length;
  const enReporte = datos.cuadre.filter((entrada) => entrada.cifra.startsWith(`${cifra.codigo}_`));
  const cuadradas = enReporte.filter((entrada) => entrada.cuadra).length;
  let reporte = `<span class="suave">${cifra.fuera ?? "no se muestra"}</span>`;
  let estado = `<span class="suave">${cifra.fuera ?? ""}</span>`;
  if (enReporte.length) {
    const cuadra = cuadradas === enReporte.length;
    reporte = `${cuadradas} de ${enReporte.length}`;
    estado = `<span class="fuerte" style="color:${cuadra ? colores.bien : colores.falla}">${cuadra ? "Cuadra" : "No cuadra"}</span>`;
  }
  return (
    `<tr><td>${escapar(cifra.nombre)}</td><td class="suave">${cifra.tipo}</td><td>${cifra.valor(v, rango)}</td>` +
    `<td class="num">${enPython || "sin cifra"}</td><td class="num">${reporte}</td><td class="num suave">en R4</td><td>${estado}</td></tr>`
  );
}

/**
 * Dibuja el overlay «Origen y cifras de control».
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarOrigen(datos, colores) {
  const filas = CIFRAS_CONTROL.map((cifra) => filaControl(cifra, datos, colores)).join("");
  const parametros = PARAMETROS_EMBUDO.map(
    (fila) => `<tr>${fila.map((valor, indice) => `<td${indice ? ' class="num"' : ""}>${valor}</td>`).join("")}</tr>`,
  ).join("");
  const cuadradas = datos.cuadre.filter((entrada) => entrada.cuadra).length;
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Origen y cifras de control</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    `<div class="origen"><div class="origen-texto">` +
    `<h3>De dónde sale cada cifra</h3><p>Plenabank es un banco ficticio. Sus datos salen de un generador sintético con ` +
    `semilla ${datos.origen.semilla}: dos corridas dan los mismos bytes. Los desembolsos y el plan se calibran con el agregado ` +
    `«Empresas Bancarias» de BCRPData (Fuente: BCRP). Ninguna cifra es de un banco real.</p>` +
    `<h3>Parámetros del embudo</h3><p>No hay serie pública del embudo de la banca peruana: son supuestos escritos. ` +
    `Los estados siguen las categorías de «action taken» de HMDA (CFPB y FFIEC; Regulation C, 12 CFR 1003.4).</p>` +
    `<table><thead><tr><th>Producto</th><th class="num">Aprobación 25 / 26 %</th><th class="num">Desisten %</th>` +
    `<th class="num">Conversión %</th><th class="num">Estándar, días</th></tr></thead><tbody>${parametros}</tbody></table>` +
    `<h3>Corte</h3><p>Desembolsos desde el 02/01/2025 y solicitudes desde el 02/12/2024, con corte al ${FECHA_CORTE}. ` +
    `Cada solicitud lleva su estado a esa fecha.</p></div>` +
    `<div class="origen-tabla"><h3>Cifras de control: Python, SQL y DAX tienen que coincidir sin tolerancia</h3>` +
    `<p class="suave">Este reporte lee ${datos.cuadre.length} cifras de su SQL y cuadra ${cuadradas} con el manifiesto de Python.</p>` +
    `<table><thead><tr><th>Cifra</th><th>Tipo</th><th>Valor</th><th class="num">Python</th><th class="num">Este reporte</th>` +
    `<th class="num">DAX</th><th>Estado</th></tr></thead><tbody>${filas}</tbody></table></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal");
}
