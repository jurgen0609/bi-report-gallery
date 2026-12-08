// Propósito : dibuja los dos overlays del reporte: «¿Cómo leer?» (notación y lecturas que confunden) y
//             «Origen y cifras de control» (semilla, series del BCRP y C1 a C12 en cada cálculo).
// Entradas  : datos.json (cifras, cuadre y origen) y los colores de los tokens.
// Salidas   : el marcado de cada overlay, en coordenadas del lienzo de 1920x1080.

import { FECHA_CORTE, caja, escapar, formatear } from "./comun.js";

const ZONA_LEER = { x: 1320, y: 72, w: 600, h: 1008 };
const ZONA_ORIGEN = { x: 260, y: 110, w: 1400, h: 880 };
const SECCIONES_LEER = [
  {
    titulo: "Notación",
    texto:
      "AC es el real, en sólido. PL es el plan aprobado, en contorno. PY es el año anterior, en gris. FC es el forecast " +
      "de cierre, rayado o punteado. La notación está inspirada en IBCS; no está certificada.",
  },
  {
    titulo: "Verde y rojo",
    texto:
      "El color dice si la cifra mejora o empeora, no su signo: en la morosidad y la eficiencia, bajar es mejorar. " +
      "El signo y el lado de la barra dicen lo mismo, así que la página se lee también sin color.",
  },
  {
    titulo: "El puente",
    texto:
      "Arranca en la utilidad del plan, suma cada palanca y termina en el real. El eje empieza en 1.100, con la marca " +
      "de corte a la izquierda: desde cero, palancas de pocos millones sobre una utilidad de más de mil no se verían.",
  },
  {
    titulo: "Una barra roja junto a una tarjeta en verde",
    texto:
      "Gastos resta porque el gasto operativo va sobre el plan; la eficiencia mejora porque los ingresos " +
      "crecieron más que el gasto. Volumen resta porque mide el saldo promedio del año, y la tarjeta de colocaciones " +
      "mira solo el saldo del mes de cierre: un saldo que empezó bajo el plan y lo pasó después da las dos lecturas.",
  },
  {
    titulo: "El forecast y el T4",
    texto:
      "De enero a setiembre, el forecast es el real. De octubre a diciembre, es el plan de cada línea por la razón entre " +
      "real y plan acumulada del año. Finanzas lo publica al cierre de setiembre: con un mes de cierre anterior, el " +
      "cierre muestra el real al mes y el plan del resto. El plan del T4 lleva otros ingresos que el año no ha tenido: " +
      "el panel de cierre muestra cuánto pesan.",
  },
  {
    titulo: "Hasta dónde baja el plan",
    texto:
      "El plan es mensual, por agencia y producto. No baja a segmento ni a ejecutivo: a ese nivel el reporte muestra " +
      "el real y dice que no hay plan, nunca lo reparte en silencio.",
  },
];
const DESCRIPCIONES_CIFRA = {
  c01_utilidad_ac_ene_set_2026: "C1 Utilidad AC, ene. a set. 2026",
  c02_utilidad_ac_ene_set_2025: "C2 Utilidad AC, ene. a set. 2025",
  c03_utilidad_ac_2025: "C3 Utilidad AC de 2025",
  c04_colocaciones_set_2026: "C4 Colocaciones AC, set. 2026",
  c05_cartera_atrasada_set_2026: "C5 Cartera atrasada AC, set. 2026",
  c06_eficiencia_ac_pct: "C6 Eficiencia AC (%)",
  c07_colocaciones_pl_set_2026: "C7 Colocaciones PL, set. 2026",
  c07_eficiencia_pl_pct: "C7 Eficiencia PL (%)",
  c07_morosidad_pl_pct: "C7 Morosidad PL (%)",
  c07_utilidad_pl_2025: "C7 Utilidad PL de 2025",
  c07_utilidad_pl_2026: "C7 Utilidad PL de 2026",
  c07_utilidad_pl_ene_set_2026: "C7 Utilidad PL, ene. a set. 2026",
  c08_patrimonio_ac_set_2026: "C8 Patrimonio AC, set. 2026",
  c09_plan_prorrateado_ene_set_2026: "C9 Plan prorrateado por día",
  c10_brecha_utilidad: "C10 Brecha de utilidad",
  c10_gastos: "C10 Palanca gastos",
  c10_mix: "C10 Palanca mix",
  c10_otros: "C10 Palanca otros",
  c10_riesgo: "C10 Palanca riesgo de crédito",
  c10_tasa: "C10 Palanca tasa",
  c10_volumen: "C10 Palanca volumen",
  c11_desembolsos_filas_ene_set_2026: "C11 Desembolsos, filas",
  c11_desembolsos_monto_ene_set_2026: "C11 Desembolsos, monto",
  c12_utilidad_fc_ene_set_2026: "C12 Utilidad FC, ene. a set. 2026",
};
const SERIES_BCRP = [
  ["PN07782EM", "Utilidad acumulada"],
  ["PN00552MM, PN00573MM", "Crédito al sector privado, MN y ME"],
  ["PN01210PM", "Tipo de cambio bancario"],
  ["PN07746EM", "Cartera atrasada sobre colocaciones"],
  ["PN07764EM", "Gastos operativos sobre margen e ingresos por servicios"],
  ["PN07728EM", "Crecimiento mensual de colocaciones"],
  ["PN07807NM, PN07816NM", "TAMN y TIPMN"],
  ["PN07841NM a PN07848NM", "Tasas por tipo de crédito"],
  ["PN00533MM, PN00534MM", "Saldos de consumo e hipotecario"],
  ["PM06279MA, PM06276MA", "ROE y cobertura, anuales"],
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
 * Dibuja el overlay «Origen y cifras de control» con los tres cálculos de cada cifra.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarOrigen(datos, colores) {
  const deDbt = Object.fromEntries(datos.consultas.cifras.map((cifra) => [cifra.Codigo, cifra.Valor]));
  const delPrototipo = Object.fromEntries(datos.cuadre.map((entrada) => [entrada.cifra, entrada]));
  const filas = Object.entries(datos.origen.totales)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([cifra, valor]) => {
      // Cada cálculo se muestra con los decimales que fija el manifiesto para esa cifra.
      const decimales = valor.includes(".") ? valor.split(".")[1].length : 0;
      const sql = Number(deDbt[cifra]);
      const prototipo = delPrototipo[cifra];
      const cuadra = sql === Number(valor) && (prototipo === undefined || prototipo.cuadra);
      const delReporte = prototipo ? formatear(Number(prototipo.obtenido), decimales) : "no se muestra";
      return (
        `<tr><td>${escapar(DESCRIPCIONES_CIFRA[cifra] ?? cifra)}</td><td class="num">${formatear(Number(valor), decimales)}</td>` +
        `<td class="num">${formatear(sql, decimales)}</td><td class="num">${delReporte}</td>` +
        `<td class="num suave">en R4</td>` +
        `<td class="fuerte" style="color:${cuadra ? colores.bien : colores.falla}">${cuadra ? "Cuadra" : "No cuadra"}</td></tr>`
      );
    })
    .join("");
  const series = SERIES_BCRP.map(([codigo, nombre]) => `<li><b>${codigo}</b> ${escapar(nombre)}</li>`).join("");
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Origen y cifras de control</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    `<div class="origen"><div class="origen-texto">` +
    `<h3>De dónde sale cada cifra</h3><p>Plenabank es un banco ficticio. Sus datos salen de un generador sintético con ` +
    `semilla ${datos.origen.semilla}: dos corridas dan los mismos bytes. Las magnitudes se calibran con el agregado ` +
    `«Empresas Bancarias» de BCRPData (Fuente: BCRP), escaladas al 10 %. Ninguna cifra es de un banco real.</p>` +
    `<h3>Series del BCRP</h3><ul>${series}</ul>` +
    `<h3>Corte</h3><p>Real de enero de 2025 a setiembre de 2026, con corte al ${FECHA_CORTE}.</p></div>` +
    `<div class="origen-tabla"><h3>Cifras de control: tres cálculos que tienen que coincidir</h3>` +
    `<table><thead><tr><th>Cifra</th><th>Python</th><th>SQL (dbt)</th><th>Este reporte</th><th>DAX</th><th>Estado</th></tr></thead>` +
    `<tbody>${filas}</tbody></table></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal");
}
