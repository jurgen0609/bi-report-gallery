// Propósito : dibuja la página 1, resultados frente al plan: cinco tarjetas con su varianza, el puente del plan
//             al real de la utilidad y el cierre proyectado con el riesgo de otros ingresos del T4.
// Entradas  : datos.json (indicadores, puente, contexto_puente, resultado, utilidad_mensual y cierre) y los
//             colores de los tokens.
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

const TARJETAS = [
  {
    indicador: "utilidad",
    nombre: "Utilidad neta acumulada",
    unidad: "mill.",
    decimales: 1,
    esRazon: false,
    esMejorSiSube: true,
    nota: "Más es mejor",
  },
  {
    indicador: "roe",
    nombre: "ROE acumulado, anualizado",
    unidad: "%",
    decimales: 1,
    esRazon: true,
    esMejorSiSube: true,
    nota: "Utilidad anualizada sobre patrimonio promedio",
  },
  {
    indicador: "colocaciones",
    nombre: "Colocaciones a fin de mes",
    unidad: "mill.",
    decimales: 0,
    esRazon: false,
    esMejorSiSube: true,
    nota: "Saldo de créditos directos. Más es mejor",
  },
  {
    indicador: "morosidad",
    nombre: "Morosidad",
    unidad: "%",
    decimales: 2,
    esRazon: true,
    esMejorSiSube: false,
    nota: "Menos es mejor. Por producto en la página 2",
  },
  {
    indicador: "eficiencia",
    nombre: "Eficiencia",
    unidad: "%",
    decimales: 1,
    esRazon: true,
    esMejorSiSube: false,
    nota: "Gasto operativo sobre ingresos. Menos es mejor",
  },
];
const FILA_TARJETAS = { y: 152, h: 216, ancho: 345.6, canaleta: 24, x: 48 };
const PANEL_PUENTE = { x: 48, y: 392, w: 1208, h: 628 };
const PANEL_CIERRE = { x: 1280, y: 392, w: 592, h: 628 };
const RELLENO_PANEL = 24;
// El eje del puente empieza en 1.100: con cero, palancas de 4 millones sobre 1.190 no se verían.
const PISO_PUENTE = 1100;
const TECHO_PUENTE = 1320;
const ALTO_PUENTE = 440;
const BASE_PUENTE = 410;
const ANCHO_BARRA_PUENTE = 88;
const LARGO_MAXIMO_MINIBARRA = 54;
const NOMBRES_PASO = {
  plan: "Plan",
  volumen: "Volumen",
  mix: "Mix",
  tasa: "Tasa",
  riesgo: "Riesgo de crédito",
  gastos: "Gastos",
  otros: "Otros",
  real: "Real",
};
const NOMBRES_INDICADOR = {
  utilidad: "la utilidad",
  roe: "el ROE",
  colocaciones: "las colocaciones",
  morosidad: "la mora",
  eficiencia: "la eficiencia",
};

// Tarjetas

/**
 * Texto de una varianza de tarjeta: monto con su porcentaje, o puntos porcentuales en una razón.
 * @param {object} tarjeta - definición de la tarjeta.
 * @param {number} real - valor real.
 * @param {number} referencia - plan o año anterior.
 * @returns {string} la varianza.
 */
function textoVarianza(tarjeta, real, referencia) {
  const delta = real - referencia;
  if (tarjeta.esRazon) {
    return `${conSigno(delta, tarjeta.decimales)} pp`;
  }
  return `${conSigno(delta, tarjeta.decimales)} (${conSigno(variacionPorcentual(real, referencia), 1)} %)`;
}

/**
 * Una fila de varianza con su mini barra contra un eje.
 * @param {string} referencia - ΔPL o ΔPY.
 * @param {number} delta - real menos referencia.
 * @param {number} escala - píxeles por unidad.
 * @param {string} color - color de bien o de falla.
 * @param {string} texto - la varianza escrita.
 * @returns {string} el marcado de la fila.
 */
function filaVarianza(referencia, delta, escala, color, texto) {
  const largo = Math.max(2, Math.abs(delta) * escala);
  const izquierda = delta >= 0 ? 60 : 60 - largo;
  return (
    `<div class="varianza"><span class="ref">${referencia}</span>` +
    `<span class="pista"><span class="eje"></span>` +
    `<span class="barra" style="left:${izquierda}px;width:${largo}px;background:${color}"></span></span>` +
    `<span class="fuerte" style="color:${color}">${escapar(texto)}</span></div>`
  );
}

/**
 * Una tarjeta de KPI con su ΔPL y su ΔPY.
 * @param {object} tarjeta - definición de la tarjeta.
 * @param {object} cifras - fila de indicadores: Ejecutado, Plan y AnioAnterior.
 * @param {number} indice - posición en la fila.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la tarjeta.
 */
function dibujarTarjeta(tarjeta, cifras, indice, colores) {
  const deltaPlan = cifras.Ejecutado - cifras.Plan;
  const deltaPrevio = cifras.Ejecutado - cifras.AnioAnterior;
  const escala = LARGO_MAXIMO_MINIBARRA / Math.max(Math.abs(deltaPlan), Math.abs(deltaPrevio));
  const colorPlan = colorVarianza(deltaPlan, tarjeta.esMejorSiSube, colores);
  const colorPrevio = colorVarianza(deltaPrevio, tarjeta.esMejorSiSube, colores);
  // La tarjeta que va peor que el plan lleva el borde de falla: es la que el directorio tiene que ver.
  const borde = colorPlan === colores.falla ? `2px solid ${colores.falla}` : `1px solid ${colores.borde}`;
  const zona = {
    x: FILA_TARJETAS.x + indice * (FILA_TARJETAS.ancho + FILA_TARJETAS.canaleta),
    y: FILA_TARJETAS.y,
    w: FILA_TARJETAS.ancho,
    h: FILA_TARJETAS.h,
  };
  const contenido =
    `<p class="etiqueta">${escapar(tarjeta.nombre)}</p>` +
    `<p class="valor">${formatear(cifras.Ejecutado, tarjeta.decimales)}<span class="unidad"> ${tarjeta.unidad}</span></p>` +
    filaVarianza("ΔPL", deltaPlan, escala, colorPlan, textoVarianza(tarjeta, cifras.Ejecutado, cifras.Plan)) +
    filaVarianza(
      "ΔPY",
      deltaPrevio,
      escala,
      colorPrevio,
      textoVarianza(tarjeta, cifras.Ejecutado, cifras.AnioAnterior),
    ) +
    `<p class="nota">${escapar(tarjeta.nota)}</p>`;
  return caja(zona, contenido, "panel tarjeta", `border:${borde}`);
}

// Puente del plan al real

/**
 * Altura en el SVG del puente para un valor de utilidad.
 * @param {number} valor - utilidad en millones.
 * @returns {number} la coordenada y.
 */
function alturaPuente(valor) {
  return BASE_PUENTE - ((valor - PISO_PUENTE) * (BASE_PUENTE - 20)) / (TECHO_PUENTE - PISO_PUENTE);
}

/**
 * Estilo de un paso del puente: el plan en contorno, el real sólido y cada palanca en verde o en rojo.
 * @param {object} actual - fila de la consulta puente.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{color: string, relleno: string, contorno: string}} el color del valor y el de la barra.
 */
function estiloPaso(actual, colores) {
  if (actual.Paso === "plan") {
    return { color: colores.tinta, relleno: "#FFFFFF", contorno: ` stroke="${colores.principal}" stroke-width="1.5"` };
  }
  if (actual.Paso === "real") {
    return { color: colores.tinta, relleno: colores.principal, contorno: "" };
  }
  const color = actual.Valor >= 0 ? colores.bien : colores.falla;
  return { color, relleno: color, contorno: "" };
}

/**
 * Dibuja las barras, conectores, valores y nombres del puente.
 * @param {object[]} pasos - filas de la consulta puente, en orden.
 * @param {number} anchoUtil - ancho del área del gráfico.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG del puente.
 */
function dibujarBarrasPuente(pasos, anchoUtil, colores) {
  const paso = anchoUtil / pasos.length;
  let acumulado = 0;
  let trazos = "";
  let textos = "";
  pasos.forEach((actual, indice) => {
    const x = indice * paso + (paso - ANCHO_BARRA_PUENTE) / 2;
    const esExtremo = actual.Paso === "plan" || actual.Paso === "real";
    const desde = esExtremo ? PISO_PUENTE : acumulado;
    const hasta = esExtremo ? actual.Valor : acumulado + actual.Valor;
    const { color, relleno, contorno } = estiloPaso(actual, colores);
    trazos += `<path d="${rectangulo(x, ANCHO_BARRA_PUENTE, alturaPuente(desde), alturaPuente(hasta))}" fill="${relleno}"${contorno}/>`;
    if (indice < pasos.length - 1) {
      const yConector = alturaPuente(hasta);
      trazos += `<path d="M${x + ANCHO_BARRA_PUENTE} ${yConector}H${x + paso}" stroke="${colores.conector}" stroke-dasharray="3 3"/>`;
    }
    const valor = esExtremo ? formatear(actual.Valor, 1) : conSigno(actual.Valor, 1);
    const yValor = alturaPuente(Math.max(desde, hasta)) - 10;
    const centro = x + ANCHO_BARRA_PUENTE / 2;
    textos +=
      `<text x="${centro}" y="${yValor}" text-anchor="middle" font-size="15" font-weight="600" fill="${color}">${valor}</text>` +
      `<text x="${centro}" y="${BASE_PUENTE + 24}" text-anchor="middle" font-size="14" fill="${colores.tintaSuave}">${NOMBRES_PASO[actual.Paso]}</text>`;
    acumulado = hasta;
  });
  // Marca de corte del eje: dos trazos inclinados sobre la línea base, a la izquierda.
  const eje =
    `<line x1="0" y1="${BASE_PUENTE}" x2="${anchoUtil}" y2="${BASE_PUENTE}" stroke="${colores.tinta}"/>` +
    `<path d="M2 ${BASE_PUENTE + 5}l8 -10M8 ${BASE_PUENTE + 5}l8 -10" stroke="${colores.tinta}" stroke-width="1.5"/>`;
  return `<svg width="${anchoUtil}" height="${ALTO_PUENTE}" role="img" aria-label="Puente de la utilidad del plan al real">${trazos}${eje}${textos}</svg>`;
}

/**
 * Las líneas de contexto bajo el puente: por qué Volumen, Riesgo, Gastos y Otros tienen ese valor.
 * @param {object} datos - datos.json.
 * @returns {string[]} una línea por palanca, con su nombre y su lectura.
 */
function armarContextoPuente(datos) {
  const valor = (paso) => fila(datos, "puente", "Paso", paso).Valor;
  const concepto = (nombre) => fila(datos, "contexto_puente", "Concepto", nombre);
  const promedio = concepto("saldo_promedio");
  const cierre = concepto("saldo_cierre");
  const gasto = concepto("gasto_operativo");
  const ingreso = concepto("ingreso_operativo");
  const provisiones = fila(datos, "resultado", "Orden", 4);
  const brecha = (nombre) => concepto(nombre).Ejecutado - concepto(nombre).Plan;
  const relativo = (actual) => (100 * (actual.Ejecutado - actual.Plan)) / Math.abs(actual.Plan);
  const lado = (actual) => (actual.Ejecutado >= actual.Plan ? "sobre" : "bajo");
  const eficienciaReal = (100 * gasto.Ejecutado) / ingreso.Ejecutado;
  const eficienciaPlan = (100 * gasto.Plan) / ingreso.Plan;
  return [
    `<b>Volumen ${conSigno(valor("volumen"), 1)}:</b> el saldo promedio del año va ${formatear(Math.abs(relativo(promedio)), 1)} % ${lado(promedio)} el plan; el de setiembre, ${formatear(Math.abs(relativo(cierre)), 1)} % ${lado(cierre)} él.`,
    `<b>Riesgo de crédito ${conSigno(valor("riesgo"), 1)}:</b> el gasto en provisiones va ${formatear(relativo({ Ejecutado: -provisiones.Ejecutado, Plan: -provisiones.Plan }), 1)} % sobre el plan.`,
    `<b>Gastos ${conSigno(valor("gastos"), 1)}:</b> el gasto operativo va ${formatear(relativo(gasto), 1)} % sobre el plan y los ingresos, ${formatear(relativo(ingreso), 1)} %: la eficiencia mejora ${formatear(eficienciaPlan - eficienciaReal, 1)} pp.`,
    `<b>Otros ${conSigno(valor("otros"), 1)}:</b> servicios ${conSigno(brecha("servicios"), 1)}, impuesto ${conSigno(brecha("impuesto"), 1)} y otros ingresos y gastos ${conSigno(brecha("otros_ingresos_gastos"), 1)}.`,
  ];
}

/**
 * El panel del puente, con su título, el gráfico y el contexto.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarPuente(datos, colores) {
  const pasos = [...datos.consultas.puente].sort((a, b) => a.Orden - b.Orden);
  const anchoUtil = PANEL_PUENTE.w - 2 * RELLENO_PANEL;
  const contexto = armarContextoPuente(datos)
    .map((linea) => `<li>${linea}</li>`)
    .join("");
  const contenido =
    `<p class="titulo-panel">Del plan al real: qué palanca movió la utilidad</p>` +
    `<p class="sub-panel">Utilidad neta acumulada de enero a setiembre, millones de soles. El eje empieza en 1.100 para que se vean las palancas.</p>` +
    `<div class="grafico">${dibujarBarrasPuente(pasos, anchoUtil, colores)}</div>` +
    `<ul class="contexto">${contexto}</ul>`;
  return caja(PANEL_PUENTE, contenido, "panel");
}

// Cierre proyectado

/**
 * El acumulado del año: real hasta el cierre, forecast punteado después y plan fino con puntos huecos.
 * @param {object[]} meses - filas de utilidad_mensual.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG del acumulado.
 */
function dibujarAcumulado(meses, colores) {
  const ancho = 544;
  const alto = 262;
  const base = 238;
  const maximo = 1800;
  const x = (mes) => 16 + ((mes - 1) * (ancho - 96)) / 11;
  const y = (valor) => base - (valor * (base - 8)) / maximo;
  const linea = (filas, columna) => filas.map((m, i) => `${i ? "L" : "M"}${x(m.Mes)} ${y(m[columna])}`).join("");
  const reales = meses.filter((m) => m.Mes <= MES_CIERRE);
  const proyectados = meses.filter((m) => m.Mes >= MES_CIERRE);
  const ultimo = meses[meses.length - 1];
  const puntos = meses
    .map(
      (m) =>
        `<circle cx="${x(m.Mes)}" cy="${y(m.PlanAcumulado)}" r="2.5" fill="#FFFFFF" stroke="${colores.principal}"/>`,
    )
    .join("");
  const etiquetas = meses
    .map(
      (m) =>
        `<text x="${x(m.Mes)}" y="${base + 18}" text-anchor="middle" font-size="12" fill="${colores.tintaSuave}">${MESES_CORTOS[m.Mes - 1]}</text>`,
    )
    .join("");
  const franja = x(MES_CIERRE) + (x(MES_CIERRE + 1) - x(MES_CIERRE)) / 2;
  return (
    `<svg width="${ancho}" height="${alto}" role="img" aria-label="Utilidad acumulada de 2026: real, forecast y plan">` +
    `<rect x="${franja}" y="0" width="${x(12) + 12 - franja}" height="${base}" fill="${colores.lienzo}"/>` +
    `<text x="${franja + 6}" y="14" font-size="12" fill="${colores.tintaSuave}">T4</text>` +
    `<line x1="0" y1="${base}" x2="${ancho - 80}" y2="${base}" stroke="${colores.tinta}"/>` +
    `<path d="${linea(meses, "PlanAcumulado")}" fill="none" stroke="${colores.principal}" stroke-width="1.2"/>${puntos}` +
    `<path d="${linea(reales, "EjecutadoAcumulado")}" fill="none" stroke="${colores.principal}" stroke-width="3"/>` +
    `<path d="${linea(proyectados, "ForecastAcumulado")}" fill="none" stroke="${colores.principal}" stroke-width="3" stroke-dasharray="6 5"/>` +
    `<text x="${x(12) + 10}" y="${y(ultimo.ForecastAcumulado) - 4}" font-size="13" font-weight="600" fill="${colores.tinta}">FC ${formatear(ultimo.ForecastAcumulado, 0)}</text>` +
    `<text x="${x(12) + 10}" y="${y(ultimo.PlanAcumulado) + 14}" font-size="13" fill="${colores.tintaSuave}">PL ${formatear(ultimo.PlanAcumulado, 0)}</text>` +
    `<text x="${x(MES_CIERRE) - 8}" y="${y(reales[reales.length - 1].EjecutadoAcumulado) - 12}" text-anchor="end" font-size="13" font-weight="600" fill="${colores.tinta}">Set ${formatear(reales[reales.length - 1].EjecutadoAcumulado, 0)}</text>` +
    `${etiquetas}</svg>`
  );
}

/**
 * Las barras del cierre del año contra el plan anual, con y sin los otros ingresos del T4.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de las cuatro filas.
 */
function dibujarBarrasCierre(datos, colores) {
  const valor = (concepto) => fila(datos, "cierre", "Concepto", concepto).Valor;
  const plan = valor("plan_anual");
  const filas = [
    { nombre: "Plan anual (PL)", cifra: plan, relleno: "#FFFFFF", contorno: colores.principal, delta: null },
    {
      nombre: "Forecast (FC)",
      cifra: valor("cierre_forecast"),
      relleno: "url(#rayaCierre)",
      contorno: colores.principal,
      delta: valor("cierre_forecast") - plan,
    },
    {
      nombre: "FC sin otros del T4",
      cifra: valor("cierre_sin_otros_t4"),
      relleno: "url(#rayaCierre)",
      contorno: colores.falla,
      delta: valor("cierre_sin_otros_t4") - plan,
    },
    {
      nombre: "Cierre 2025 (PY)",
      cifra: valor("anio_anterior"),
      relleno: colores.serieSecundaria,
      contorno: colores.serieSecundaria,
      delta: null,
    },
  ];
  const escala = 230 / 1800;
  return filas
    .map((actual) => {
      const delta =
        actual.delta === null
          ? ""
          : `<span class="fuerte" style="color:${colorVarianza(actual.delta, true, colores)}">${conSigno(actual.delta, 1)}</span>`;
      return (
        `<div class="fila-cierre"><span class="nombre-cierre">${actual.nombre}</span>` +
        `<svg width="236" height="20" aria-hidden="true">${patronRayado("rayaCierre", colores.principal)}` +
        `<rect x="0.75" y="2.75" width="${actual.cifra * escala}" height="14.5" fill="${actual.relleno}" stroke="${actual.contorno}" stroke-width="1.5"/></svg>` +
        `<span class="cifra-cierre">${formatear(actual.cifra, 1)}</span>${delta}</div>`
      );
    })
    .join("");
}

/**
 * El panel del cierre proyectado.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCierre(datos, colores) {
  const valor = (concepto) => fila(datos, "cierre", "Concepto", concepto).Valor;
  const forecast = valor("cierre_forecast");
  const plan = valor("plan_anual");
  const otrosT4 = valor("otros_t4_forecast");
  const lado = forecast >= plan ? "sobre" : "bajo";
  const sinOtros = valor("cierre_sin_otros_t4") - plan;
  const titulo = `Cierre proyectado ${formatear(forecast, 0)} millones, ${formatear(Math.abs(forecast - plan), 0)} ${lado} el plan; ${formatear(otrosT4, 0)} dependen de otros ingresos del T4`;
  const riesgo =
    `El plan y el forecast del T4 cuentan con ${formatear(otrosT4, 0)} millones de otros ingresos y gastos, una línea que de enero a setiembre sumó ${formatear(valor("otros_ene_set_real"), 0)}. ` +
    `Sin ellos, el cierre queda ${formatear(Math.abs(sinOtros), 1)} ${sinOtros >= 0 ? "sobre" : "bajo"} el plan anual.`;
  const contenido =
    `<p class="titulo-panel">${escapar(titulo)}</p>` +
    `<p class="sub-panel">Utilidad neta acumulada de 2026: AC sólido, FC punteado, PL fino con puntos huecos</p>` +
    `<div class="grafico">${dibujarAcumulado(datos.consultas.utilidad_mensual, colores)}</div>` +
    `<div class="barras-cierre">${dibujarBarrasCierre(datos, colores)}</div>` +
    `<p class="riesgo">${escapar(riesgo)}</p>`;
  return caja(PANEL_CIERRE, contenido, "panel");
}

// Página

/**
 * Titular de hallazgo: la brecha de utilidad y qué indicadores van peor que el plan.
 * @param {object} datos - datos.json.
 * @returns {string} el titular.
 */
export function armarTitularTablero(datos) {
  const utilidad = fila(datos, "indicadores", "Indicador", "utilidad");
  const brecha = utilidad.Ejecutado - utilidad.Plan;
  const peores = TARJETAS.filter((tarjeta) => {
    const cifras = fila(datos, "indicadores", "Indicador", tarjeta.indicador);
    return cifras.Ejecutado - cifras.Plan >= 0 !== tarjeta.esMejorSiSube;
  }).map((tarjeta) => NOMBRES_INDICADOR[tarjeta.indicador]);
  const inicio = `Utilidad ${formatear(Math.abs(brecha), 0)} millones ${brecha >= 0 ? "sobre" : "bajo"} el plan a setiembre`;
  if (peores.length === 0) {
    return `${inicio}; las cinco cifras van mejor que lo previsto`;
  }
  if (peores.length === 1) {
    return `${inicio}; ${peores[0]} es la única cifra que va peor que lo previsto`;
  }
  return `${inicio}; van peor que lo previsto ${peores.join(", ")}`;
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarTablero(datos, colores) {
  const tarjetas = TARJETAS.map((tarjeta, indice) =>
    dibujarTarjeta(tarjeta, fila(datos, "indicadores", "Indicador", tarjeta.indicador), indice, colores),
  ).join("");
  return {
    titular: armarTitularTablero(datos),
    contenido: tarjetas + dibujarPuente(datos, colores) + dibujarCierre(datos, colores),
  };
}
