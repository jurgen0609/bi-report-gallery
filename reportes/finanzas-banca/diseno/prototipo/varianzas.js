// Propósito : dibuja la página 2, tabla de varianzas: el estado de resultados con barras de varianza, la
//             utilidad por mes y el bloque de cartera y actividad.
// Entradas  : datos.json (resultado, utilidad_mensual, indicadores, mora_producto y puente) y los colores de
//             los tokens.
// Salidas   : el titular de hallazgo y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  MESES_CORTOS,
  MES_CIERRE,
  caja,
  colorVarianza,
  conSigno,
  escapar,
  fila,
  formatear,
  patronRayado,
  rectangulo,
  variacionPorcentual,
} from "./comun.js";

const PANEL_TABLA = { x: 48, y: 152, w: 1208, h: 868 };
const PANEL_MESES = { x: 1280, y: 152, w: 592, h: 422 };
const PANEL_CARTERA = { x: 1280, y: 598, w: 592, h: 422 };
const ALTO_FILA = 54;
const LARGO_MAXIMO_BARRA = 38;
// Cada columna de varianza tiene su eje; las escalas son por columna, como en el informe IBCS firmado.
const COLUMNAS_VARIANZA = [
  { clave: "deltaPlan", eje: 610, esPorcentaje: false },
  { clave: "porcentajePlan", eje: 770, esPorcentaje: true },
  { clave: "deltaPrevio", eje: 930, esPorcentaje: false },
  { clave: "porcentajePrevio", eje: 1070, esPorcentaje: true },
];
const ENCABEZADOS = [
  { texto: "PY", derecha: 340 },
  { texto: "PL", derecha: 420 },
  { texto: "AC", derecha: 510 },
];
const NOMBRES_PALANCA = {
  volumen: "El volumen",
  mix: "El mix",
  tasa: "La tasa",
  riesgo: "El riesgo de crédito",
  gastos: "El gasto",
  otros: "Otros",
};
const NUMEROS = ["", "un", "dos", "tres", "los cuatro"];

// Tabla de varianzas

/**
 * Calcula las cuatro varianzas de una línea; con el signo del estado de resultados, positiva es mejora.
 * @param {object} linea - fila de resultado.
 * @returns {Record<string, number>} ΔPL, ΔPL %, ΔPY y ΔPY %.
 */
function calcularVarianzas(linea) {
  return {
    deltaPlan: linea.Ejecutado - linea.Plan,
    porcentajePlan: variacionPorcentual(linea.Ejecutado, linea.Plan),
    deltaPrevio: linea.Ejecutado - linea.AnioAnterior,
    porcentajePrevio: variacionPorcentual(linea.Ejecutado, linea.AnioAnterior),
  };
}

/**
 * Una celda de varianza: barra para el monto, alfiler para el porcentaje, con su rótulo.
 * @param {object} columna - definición de la columna.
 * @param {number} valor - la varianza.
 * @param {number} escala - píxeles por unidad de la columna.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la celda.
 */
function dibujarCeldaVarianza(columna, valor, escala, colores) {
  const largo = Math.max(2, Math.abs(valor) * escala);
  const izquierda = valor >= 0 ? columna.eje : columna.eje - largo;
  const color = colorVarianza(valor, true, colores);
  const texto = columna.esPorcentaje ? `${conSigno(valor, 1)} %` : conSigno(valor, 1);
  const fin = valor >= 0 ? columna.eje + largo : columna.eje - largo;
  const rotulo = valor >= 0 ? `left:${fin + 6}px;text-align:left` : `left:${fin - 66}px;text-align:right`;
  const marca = columna.esPorcentaje
    ? `<span class="abs" style="left:${izquierda}px;top:26px;width:${largo}px;height:2px;background:${color}"></span>` +
      `<span class="abs" style="left:${fin - 4}px;top:23px;width:8px;height:8px;background:${colores.tinta}"></span>`
    : `<span class="abs" style="left:${izquierda}px;top:15px;width:${largo}px;height:24px;background:${color}"></span>`;
  return (
    `<span class="abs eje-varianza" style="left:${columna.eje}px"></span>${marca}` +
    `<span class="abs rotulo-varianza" style="${rotulo}">${texto}</span>`
  );
}

/**
 * El panel del estado de resultados con sus varianzas.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarTabla(datos, colores) {
  const lineas = [...datos.consultas.resultado].sort((a, b) => a.Orden - b.Orden);
  const varianzas = lineas.map(calcularVarianzas);
  const escalas = Object.fromEntries(
    COLUMNAS_VARIANZA.map((columna) => [
      columna.clave,
      LARGO_MAXIMO_BARRA / Math.max(...varianzas.map((actual) => Math.abs(actual[columna.clave]))),
    ]),
  );
  const encabezado =
    `<div class="rel encabezado-tabla"><span class="abs" style="left:0">Línea, enero a setiembre</span>` +
    ENCABEZADOS.map(
      (actual) =>
        `<span class="abs ${actual.texto === "AC" ? "fuerte tinta" : ""}" style="left:${actual.derecha - 80}px;width:80px;text-align:right">${actual.texto}</span>`,
    ).join("") +
    ["ΔPL", "ΔPL %", "ΔPY", "ΔPY %"]
      .map(
        (texto, indice) =>
          `<span class="abs" style="left:${COLUMNAS_VARIANZA[indice].eje - 60}px;width:120px;text-align:center">${texto}</span>`,
      )
      .join("") +
    "</div>";
  const filas = lineas
    .map((linea, indice) => {
      const celdas = COLUMNAS_VARIANZA.map((columna) =>
        dibujarCeldaVarianza(columna, varianzas[indice][columna.clave], escalas[columna.clave], colores),
      ).join("");
      return (
        `<div class="rel fila-tabla ${linea.EsTotal ? "total" : ""}" style="height:${ALTO_FILA}px">` +
        `<span class="abs linea">${escapar(linea.Rubro)}</span>` +
        `<span class="abs cifra suave" style="left:260px">${formatear(linea.AnioAnterior, 1)}</span>` +
        `<span class="abs cifra suave" style="left:340px">${formatear(linea.Plan, 1)}</span>` +
        `<span class="abs cifra" style="left:420px;width:90px">${formatear(linea.Ejecutado, 1)}</span>` +
        `${celdas}</div>`
      );
    })
    .join("");
  const nota =
    "A la derecha del eje, el resultado mejora; a la izquierda, empeora. Los gastos van con signo negativo: una barra roja " +
    "en un gasto es un gasto mayor que el del plan. Barras para el monto y alfileres para el porcentaje. Totales en negrita.";
  return caja(PANEL_TABLA, `${encabezado}${filas}<p class="nota-tabla">${nota}</p>`, "panel tabla");
}

// Utilidad por mes

/**
 * Las columnas de utilidad por mes: AC sólido, FC rayado y PL en contorno detrás.
 * @param {object[]} meses - filas de utilidad_mensual.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function dibujarColumnasMes(meses, colores) {
  const ancho = 544;
  const base = 300;
  const maximo = 180;
  const paso = ancho / 12;
  const anchoBarra = 22;
  const y = (valor) => base - (valor * (base - 24)) / maximo;
  let trazos = patronRayado("rayaMes", colores.principal);
  let textos = "";
  meses.forEach((mes, indice) => {
    const x = indice * paso + (paso - anchoBarra - 7) / 2;
    const esReal = mes.Mes <= MES_CIERRE;
    const valor = esReal ? mes.Ejecutado : mes.Forecast;
    trazos += `<path d="${rectangulo(x + 7, anchoBarra, y(0), y(mes.Plan))}" fill="#FFFFFF" stroke="${colores.principal}" stroke-width="1.2"/>`;
    trazos += esReal
      ? `<path d="${rectangulo(x, anchoBarra, y(0), y(valor))}" fill="${colores.principal}"/>`
      : `<path d="${rectangulo(x, anchoBarra, y(0), y(valor))}" fill="url(#rayaMes)" stroke="${colores.principal}"/>`;
    const color = esReal && valor < mes.Plan ? colores.falla : colores.tinta;
    textos +=
      `<text x="${x + 14}" y="${y(Math.max(valor, mes.Plan)) - 6}" text-anchor="middle" font-size="12" fill="${color}">${formatear(valor, 0)}</text>` +
      `<text x="${x + 14}" y="${base + 18}" text-anchor="middle" font-size="12" fill="${colores.tintaSuave}">${MESES_CORTOS[mes.Mes - 1]}</text>`;
  });
  const eje = `<line x1="0" y1="${base}" x2="${ancho}" y2="${base}" stroke="${colores.tinta}"/>`;
  return `<svg width="${ancho}" height="${base + 24}" role="img" aria-label="Utilidad neta por mes contra plan">${trazos}${eje}${textos}</svg>`;
}

/**
 * Nombra los meses cerrados en que la utilidad quedó bajo el plan, como un tramo si son seguidos.
 * @param {object[]} meses - filas de utilidad_mensual.
 * @returns {string} el título del panel.
 */
function tituloMeses(meses) {
  const bajo = meses.filter((mes) => mes.Mes <= MES_CIERRE && mes.Ejecutado < mes.Plan).map((mes) => mes.Mes);
  const nombres = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "setiembre"];
  if (bajo.length === 0) {
    return "Utilidad neta por mes: sobre el plan en todos los meses cerrados";
  }
  const seguidos = bajo[bajo.length - 1] - bajo[0] === bajo.length - 1;
  const tramo =
    seguidos && bajo.length > 1
      ? `de ${nombres[bajo[0] - 1]} a ${nombres[bajo[bajo.length - 1] - 1]}`
      : `en ${bajo.map((mes) => nombres[mes - 1]).join(", ")}`;
  return `Utilidad neta por mes: bajo el plan ${tramo}`;
}

/**
 * El panel de utilidad por mes.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarMeses(datos, colores) {
  const meses = datos.consultas.utilidad_mensual;
  const contenido =
    `<p class="titulo-panel">${escapar(tituloMeses(meses))}</p>` +
    `<p class="sub-panel">Millones de soles. AC de enero a setiembre, FC rayado de octubre a diciembre, PL en contorno</p>` +
    `<div class="grafico">${dibujarColumnasMes(meses, colores)}</div>`;
  return caja(PANEL_MESES, contenido, "panel");
}

// Cartera y actividad

/**
 * Una cifra del bloque de cartera con sus varianzas.
 * @param {string} nombre - etiqueta.
 * @param {string} valor - cifra formateada.
 * @param {string[]} varianzas - líneas de varianza ya con su color.
 * @returns {string} el marcado.
 */
function cifraCartera(nombre, valor, varianzas) {
  return (
    `<div class="cifra-cartera"><p class="etiqueta">${escapar(nombre)}</p><p class="valor-medio">${valor}</p>` +
    `${varianzas.map((linea) => `<p class="varianza-texto">${linea}</p>`).join("")}</div>`
  );
}

/**
 * La morosidad de cada producto: AC sólido sobre PL en contorno, con su ΔPL.
 * @param {object[]} productos - filas de mora_producto.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de las filas.
 */
function dibujarMoraProducto(productos, colores) {
  const escala = 220 / 8;
  return [...productos]
    .sort((a, b) => a.Orden - b.Orden)
    .map((producto) => {
      const delta = producto.Ejecutado - producto.Plan;
      const color = colorVarianza(delta, false, colores);
      return (
        `<div class="fila-mora"><span class="nombre-mora">${escapar(producto.Producto)}</span>` +
        `<svg width="230" height="22" aria-hidden="true">` +
        `<rect x="0.75" y="1.75" width="${producto.Plan * escala}" height="18.5" fill="#FFFFFF" stroke="${colores.principal}" stroke-width="1.5"/>` +
        `<rect x="0" y="6" width="${producto.Ejecutado * escala}" height="10" fill="${colores.principal}"/></svg>` +
        `<span class="cifra-mora">${formatear(producto.Ejecutado, 2)} %</span>` +
        `<span class="fuerte" style="color:${color}">${conSigno(delta, 2)} pp</span></div>`
      );
    })
    .join("");
}

/**
 * El panel de cartera y actividad.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCartera(datos, colores) {
  const cobertura = fila(datos, "indicadores", "Indicador", "cobertura");
  const desembolsos = fila(datos, "indicadores", "Indicador", "desembolsos_monto");
  const varianza = (real, referencia, etiqueta, decimales, esRazon) => {
    const delta = real - referencia;
    const texto = esRazon
      ? `${conSigno(delta, decimales)} pp`
      : `${conSigno(delta, decimales)} (${conSigno(variacionPorcentual(real, referencia), 1)} %)`;
    return `${etiqueta} <span class="fuerte" style="color:${colorVarianza(delta, true, colores)}">${texto}</span>`;
  };
  const contenido =
    `<p class="titulo-panel">Cartera y actividad a setiembre</p>` +
    `<div class="cifras-cartera">` +
    cifraCartera("Cobertura de la cartera atrasada", `${formatear(cobertura.Ejecutado, 0)} %`, [
      varianza(cobertura.Ejecutado, cobertura.AnioAnterior, "ΔPY", 1, true),
      `<span class="suave">El plan no fija meta de cobertura</span>`,
    ]) +
    cifraCartera("Desembolsos de enero a setiembre", `${formatear(desembolsos.Ejecutado, 0)} mill.`, [
      varianza(desembolsos.Ejecutado, desembolsos.Plan, "ΔPL", 0, false),
      varianza(desembolsos.Ejecutado, desembolsos.AnioAnterior, "ΔPY", 0, false),
    ]) +
    `</div><p class="subtitulo-bloque">Morosidad por producto: AC sólido sobre PL en contorno</p>` +
    dibujarMoraProducto(datos.consultas.mora_producto, colores);
  return caja(PANEL_CARTERA, contenido, "panel");
}

// Página

/**
 * Titular de hallazgo: la palanca que más suma, cuántos productos tienen la mora sobre el plan y la brecha
 * de los desembolsos contra su meta.
 * @param {object} datos - datos.json.
 * @returns {string} el titular.
 */
export function armarTitularVarianzas(datos) {
  const palancas = datos.consultas.puente.filter((paso) => paso.Paso in NOMBRES_PALANCA);
  const mayor = palancas.reduce((actual, candidata) => (candidata.Valor > actual.Valor ? candidata : actual));
  const sobrePlan = datos.consultas.mora_producto.filter((producto) => producto.Ejecutado > producto.Plan).length;
  const desembolsos = fila(datos, "indicadores", "Indicador", "desembolsos_monto");
  const brecha = variacionPorcentual(desembolsos.Ejecutado, desembolsos.Plan);
  const productos = sobrePlan === 1 ? "un producto" : `${NUMEROS[sobrePlan]} productos`;
  const mora = sobrePlan === 0 ? "la mora va dentro del plan" : `la mora supera el plan en ${productos}`;
  return (
    `${NOMBRES_PALANCA[mayor.Paso]} sostiene la utilidad; ${mora} ` +
    `y los desembolsos van ${formatear(Math.abs(brecha), 1)} % ${brecha >= 0 ? "sobre" : "bajo"} la meta`
  );
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarVarianzas(datos, colores) {
  return {
    titular: armarTitularVarianzas(datos),
    contenido: dibujarTabla(datos, colores) + dibujarMeses(datos, colores) + dibujarCartera(datos, colores),
  };
}
