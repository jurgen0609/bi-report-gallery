// Propósito : dibuja la página 2, «Cómo decide el modelo», sobre toda la cohorte de prueba: captura contra la
//             regla y el azar con K7 en las dos muestras (P3, D34), calibración por decil (P4), desempeño por grupo
//             (P5) y pesos con la prueba de sensibilidad (P6, D35).
// Entradas  : datos.json (captura, calibracion, grupos, pesos, variables, metricas y resumen) y los colores de los
//             tokens.
// Salidas   : el titular y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, etiquetaContexto, formatear, leerVariable, metrica, porcentaje, puntos } from "./comun.js";

const ZONA_CAPTURA = { x: 48, y: 156, w: 900, h: 426 };
const ZONA_CALIBRACION = { x: 972, y: 156, w: 900, h: 426 };
const ZONA_GRUPOS = { x: 48, y: 606, w: 900, h: 426 };
const ZONA_PESOS = { x: 972, y: 606, w: 900, h: 426 };
const PERCENTIL_CAPACIDAD = 15;
const UMBRAL_ENTRADA = 0.05;
// Rasgos de la página 2 (decisión 5 de la parada 1): internacional queda fuera porque repite nacionalidad (C9).
const RASGOS = ["Género", "Nacionalidad", "Estado civil", "Edad al ingresar", "Beca"];
const VARIABLES_AMBIGUAS = ["pension_al_dia", "deudor", "becario"];
const PESOS_VISIBLES = 12;
const METODOS = [
  { clave: "modelo", nombre: "Modelo", rol: "serieSecundaria", raya: "", grosor: 3 },
  { clave: "regla", nombre: "Regla simple", rol: "principal", raya: "9 6", grosor: 2.5 },
  { clave: "azar", nombre: "Azar", rol: "tintaSuave", raya: "2 5", grosor: 2.5 },
];
const GRAFICO_CAPTURA = { ancho: 540, alto: 300, izquierda: 46, abajo: 34, arriba: 12, derecha: 24 };
const GRAFICO_CALIBRACION = { ancho: 346, alto: 330, izquierda: 46, abajo: 34, arriba: 10, derecha: 24 };
const ANCHO_BARRA_RECALL = 150;
const ANCHO_BARRA_PESO = 160;

/**
 * Las escalas de un gráfico cuadrado de 0 a un máximo en los dos ejes.
 * @param {{ancho: number, alto: number, izquierda: number, abajo: number, arriba: number, derecha: number}} marco -
 *   tamaño y márgenes.
 * @param {number} maximo - el máximo de los dos ejes.
 * @returns {{x: function(number): number, y: function(number): number}} las escalas.
 */
function escalas(marco, maximo) {
  const ancho = marco.ancho - marco.izquierda - marco.derecha;
  const alto = marco.alto - marco.arriba - marco.abajo;
  return {
    x: (valor) => marco.izquierda + (valor / maximo) * ancho,
    y: (valor) => marco.arriba + alto - (valor / maximo) * alto,
  };
}

/**
 * Ejes con rejilla tenue cada 25 % y sus rótulos.
 * @param {object} marco - tamaño y márgenes.
 * @param {{x: function, y: function}} escala - las escalas.
 * @param {{maximo: number, formato: function(number): string, rotuloX: string}} eje - qué se rotula.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG de los ejes.
 */
function ejes(marco, escala, eje, colores) {
  const marcas = [0, 0.25, 0.5, 0.75, 1].map((fraccion) => fraccion * eje.maximo);
  const izquierda = escala.x(0);
  const derecha = escala.x(eje.maximo);
  const abajo = escala.y(0);
  return (
    marcas
      .map(
        (valor) =>
          `<line x1="${izquierda}" x2="${derecha}" y1="${escala.y(valor)}" y2="${escala.y(valor)}" stroke="${colores.borde}"/>` +
          `<text x="${izquierda - 8}" y="${escala.y(valor) + 4}" text-anchor="end" class="eje">${eje.formato(valor)}</text>` +
          `<text x="${escala.x(valor)}" y="${abajo + 18}" text-anchor="middle" class="eje">${eje.formato(valor)}</text>`,
      )
      .join("") + `<text x="${derecha}" y="${marco.alto - 2}" text-anchor="end" class="eje">${eje.rotuloX}</text>`
  );
}

/**
 * La curva de captura de un método: % de abandonos hallados por % de alumnos contactados.
 * @param {object[]} puntosMetodo - filas de captura del método, por percentil.
 * @param {{x: function, y: function}} escala - las escalas.
 * @param {object} metodo - definición del método.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la polilínea.
 */
function curva(puntosMetodo, escala, metodo, colores) {
  const coordenadas = [`${escala.x(0)},${escala.y(0)}`]
    .concat(puntosMetodo.map((fila) => `${escala.x(fila.Percentil)},${escala.y(100 * fila.Recall)}`))
    .join(" ");
  const raya = metodo.raya ? ` stroke-dasharray="${metodo.raya}"` : "";
  return (
    `<polyline points="${coordenadas}" fill="none" stroke="${colores[metodo.rol]}" ` +
    `stroke-width="${metodo.grosor}" stroke-linejoin="round"${raya}/>`
  );
}

/**
 * Muestra de línea para la leyenda de un método.
 * @param {object} metodo - definición del método.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la muestra.
 */
function muestraMetodo(metodo, colores) {
  const raya = metodo.raya ? ` stroke-dasharray="${metodo.raya}"` : "";
  return (
    `<svg width="28" height="10" aria-hidden="true"><line x1="0" x2="28" y1="5" y2="5" stroke="${colores[metodo.rol]}" ` +
    `stroke-width="${metodo.grosor}"${raya}/></svg>`
  );
}

/**
 * La fila de captura de un método en el percentil de la capacidad.
 * @param {object} datos - datos.json.
 * @param {string} metodo - modelo, regla o azar.
 * @returns {object} la fila de captura.
 */
function enCapacidad(datos, metodo) {
  return datos.consultas.captura.find((fila) => fila.Metodo === metodo && fila.Percentil === PERCENTIL_CAPACIDAD);
}

/**
 * Panel de captura (P3): las 3 curvas, la capacidad marcada y K7 en validación y en la prueba.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCaptura(datos, colores) {
  const resumen = datos.consultas.resumen[0];
  const escala = escalas(GRAFICO_CAPTURA, 100);
  const formato = (valor) => `${valor} %`;
  const curvas = METODOS.map((metodo) =>
    curva(
      datos.consultas.captura.filter((fila) => fila.Metodo === metodo.clave),
      escala,
      metodo,
      colores,
    ),
  ).join("");
  const xCapacidad = escala.x(PERCENTIL_CAPACIDAD);
  const capacidad =
    `<line x1="${xCapacidad}" x2="${xCapacidad}" y1="${escala.y(100)}" y2="${escala.y(0)}" stroke="${colores.accion}" stroke-width="2"/>` +
    `<text x="${xCapacidad + 8}" y="${escala.y(100) + 12}" class="rotulo-accion">${resumen.Capacidad} a llamar (15 %)</text>`;
  const marcas = METODOS.map((metodo) => {
    const fila = enCapacidad(datos, metodo.clave);
    return `<circle cx="${xCapacidad}" cy="${escala.y(100 * fila.Recall)}" r="5" fill="${colores[metodo.rol]}" stroke="${colores.panel}" stroke-width="2"/>`;
  }).join("");
  const grafico =
    `<svg class="grafico" width="${GRAFICO_CAPTURA.ancho}" height="${GRAFICO_CAPTURA.alto}" role="img" ` +
    `aria-label="Captura de abandonos por porcentaje contactado">` +
    `${ejes(GRAFICO_CAPTURA, escala, { maximo: 100, formato, rotuloX: "% de alumnos contactados" }, colores)}` +
    `${curvas}${capacidad}${marcas}</svg>`;
  return caja(
    ZONA_CAPTURA,
    `<p class="titulo-panel">Si llamo al 15 % de mayor riesgo, ¿cuántos abandonos encuentro?</p>` +
      `<p class="sub-panel">% de los ${resumen.Abandonos} abandonos de la prueba hallados, por % de alumnos contactados</p>` +
      `<div class="leyenda leyenda-grafico">${METODOS.map((metodo) => `<span>${muestraMetodo(metodo, colores)}${metodo.nombre}</span>`).join("")}</div>` +
      `<div class="cuerpo-panel">${grafico}${ladoCaptura(datos)}</div>`,
    "panel",
  );
}

/**
 * El costado del panel de captura: hallados en la capacidad y K7 en las dos muestras.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
function ladoCaptura(datos) {
  const resumen = datos.consultas.resumen[0];
  const filas = METODOS.map((metodo) => {
    const fila = enCapacidad(datos, metodo.clave);
    const hallados = formatear(fila.Hallados, Number.isInteger(fila.Hallados) ? 0 : 1);
    return (
      `<tr><td>${metodo.nombre}</td><td class="num fuerte">${hallados}</td>` +
      `<td class="num suave">${porcentaje(fila.Recall)}</td></tr>`
    );
  }).join("");
  const k7 = (muestra) => metrica(datos, "logística", "K2", muestra) - metrica(datos, "regla", "K2", muestra);
  return (
    `<div class="lado"><p class="rotulo-lado">Hallados entre los ${resumen.Capacidad}, en la prueba</p>` +
    `<table class="tabla-lado"><tbody>${filas}</tbody></table>` +
    `<p class="rotulo-lado">Ventaja sobre la regla (K7)</p>` +
    `<p class="cifra-lado">${puntos(k7("media de validación"))} <span class="suave">en validación</span></p>` +
    `<p class="nota-lado">Decidió la entrada del modelo: umbral ${puntos(UMBRAL_ENTRADA, 0)}.</p>` +
    `<p class="cifra-lado">${puntos(k7("prueba"))} <span class="suave">en la prueba</span></p>` +
    `<p class="nota-lado">Bajo el umbral; no se reaplica: la prueba se abrió una vez, después de decidir.</p></div>`
  );
}

/**
 * Panel de calibración (P4, K5 y K6): probabilidad media dicha contra tasa real, por decil.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCalibracion(datos, colores) {
  const deciles = datos.consultas.calibracion;
  const escala = escalas(GRAFICO_CALIBRACION, 1);
  const formato = (valor) => `${Math.round(100 * valor)} %`;
  const diagonal =
    `<line x1="${escala.x(0)}" y1="${escala.y(0)}" x2="${escala.x(1)}" y2="${escala.y(1)}" ` +
    `stroke="${colores.tintaSuave}" stroke-width="1.5" stroke-dasharray="2 5"/>`;
  const traza = deciles.map((fila) => `${escala.x(fila.ProbabilidadMedia)},${escala.y(fila.TasaReal)}`).join(" ");
  const puntosDecil = deciles
    .map(
      (fila) =>
        `<circle cx="${escala.x(fila.ProbabilidadMedia)}" cy="${escala.y(fila.TasaReal)}" r="5" ` +
        `fill="${colores.serieSecundaria}" stroke="${colores.panel}" stroke-width="2"><title>Decil ${fila.Decil}: ` +
        `dice ${porcentaje(fila.ProbabilidadMedia)}, abandonan ${porcentaje(fila.TasaReal)}</title></circle>`,
    )
    .join("");
  const grafico =
    `<svg class="grafico" width="${GRAFICO_CALIBRACION.ancho}" height="${GRAFICO_CALIBRACION.alto}" role="img" ` +
    `aria-label="Calibración por decil">` +
    `${ejes(GRAFICO_CALIBRACION, escala, { maximo: 1, formato, rotuloX: "probabilidad que dice el modelo" }, colores)}` +
    `${diagonal}<polyline points="${traza}" fill="none" stroke="${colores.serieSecundaria}" stroke-width="1.5"/>${puntosDecil}</svg>`;
  const filas = deciles
    .map(
      (fila) =>
        `<tr><td class="num">${fila.Decil}</td><td class="num">${fila.Alumnos}</td>` +
        `<td class="num">${porcentaje(fila.ProbabilidadMedia)}</td><td class="num fuerte">${porcentaje(fila.TasaReal)}</td></tr>`,
    )
    .join("");
  const brier = metrica(datos, "logística", "K5", "prueba");
  const brierAzar = metrica(datos, "azar", "K5", "prueba");
  return caja(
    ZONA_CALIBRACION,
    `<p class="titulo-panel">Cuando el modelo dice 40 %, ¿abandonan 4 de cada 10?</p>` +
      `<p class="sub-panel">Tasa real de abandono por decil de probabilidad; la diagonal punteada es la calibración perfecta</p>` +
      `<div class="cuerpo-panel">${grafico}<div class="lado ancho">` +
      `<table class="tabla-deciles"><thead><tr><th class="num">Decil</th><th class="num">Alumnos</th>` +
      `<th class="num">Dice</th><th class="num">Abandonan</th></tr></thead><tbody>${filas}</tbody></table>` +
      `<p class="nota-lado">Con 88 u 89 alumnos por decil, un desvío de unos 10 puntos en la zona media cabe en el azar. ` +
      `Brier (K5): ${formatear(brier, 4)}, contra ${formatear(brierAzar, 4)} del azar.</p></div></div>`,
    "panel",
  );
}

/**
 * Una fila de la tabla de grupos: alumnos, tasa de abandono, hallados sobre los del grupo, recall con la marca del
 * recall de toda la cohorte, y Brier.
 * @param {object} grupo - fila de grupos.
 * @param {boolean} esPrimera - si es la primera de su rasgo.
 * @param {number} recallTotal - K2 del modelo en la prueba.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la fila.
 */
function filaGrupo(grupo, esPrimera, recallTotal, colores) {
  const ancho = grupo.Recall === null ? 0 : Math.round(grupo.Recall * ANCHO_BARRA_RECALL);
  const xTotal = Math.round(recallTotal * ANCHO_BARRA_RECALL);
  const barra =
    `<svg width="${ANCHO_BARRA_RECALL}" height="12" aria-hidden="true"><rect width="${ANCHO_BARRA_RECALL}" height="12" fill="${colores.borde}"/>` +
    `<rect width="${ancho}" height="12" fill="${colores.principal}"/>` +
    `<line x1="${xTotal}" x2="${xTotal}" y1="0" y2="12" stroke="${colores.tinta}" stroke-width="2"/></svg>`;
  const chico = grupo.GrupoChico ? ' <span class="contexto">grupo chico</span>' : "";
  return (
    `<tr class="${esPrimera ? "primera" : ""}"><td>${esPrimera ? escapar(grupo.Rasgo) : ""}</td>` +
    `<td>${escapar(grupo.Grupo)}${chico}</td><td class="num">${formatear(grupo.Alumnos, 0)}</td>` +
    `<td class="num">${porcentaje(grupo.TasaAbandono)}</td>` +
    `<td class="num fuerte">${grupo.Hallados} de ${grupo.Abandonos}</td>` +
    `<td><span class="celda-barra">${barra}<span>${grupo.Recall === null ? "sin abandonos" : porcentaje(grupo.Recall)}</span></span></td>` +
    `<td class="num">${formatear(grupo.Brier, 4)}</td></tr>`
  );
}

/**
 * Panel de desempeño por grupo (P5, K8), en el orden fijado de los rasgos.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarGrupos(datos, colores) {
  const recallTotal = metrica(datos, "logística", "K2", "prueba");
  const filas = RASGOS.flatMap((rasgo) =>
    datos.consultas.grupos
      .filter((grupo) => grupo.Rasgo === rasgo)
      .map((grupo, indice) => filaGrupo(grupo, indice === 0, recallTotal, colores)),
  ).join("");
  return caja(
    ZONA_GRUPOS,
    `<p class="titulo-panel">¿Encuentra igual de bien a los abandonos de cada grupo?</p>` +
      `<p class="sub-panel">Abandonos del grupo entre los ${datos.consultas.resumen[0].Capacidad} a llamar; ` +
      `la raya es el recall de toda la cohorte (${porcentaje(recallTotal)})</p>` +
      `<table class="tabla-grupos"><thead><tr><th>Rasgo</th><th>Grupo</th><th class="num">Alumnos</th>` +
      `<th class="num">Tasa de abandono</th><th class="num">Hallados</th><th>Recall</th><th class="num">Brier</th></tr></thead>` +
      `<tbody>${filas}</tbody></table>` +
      `<p class="nota-panel">La capacidad es de toda la cohorte: llega menos a los grupos con poco abandono, como los becarios. ` +
      `Grupo chico: menos de 30 alumnos, no concluye. Internacional no se muestra: es igual a nacionalidad.</p>`,
    "panel",
  );
}

/**
 * Una barra de peso de una variable del modelo completo (D35).
 * @param {object} datos - datos.json.
 * @param {object} peso - fila de pesos.
 * @param {number} maximo - el peso mayor.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la fila.
 */
function filaPeso(datos, peso, maximo, colores) {
  const variable = leerVariable(datos, peso.Variable);
  const ancho = Math.max(2, Math.round((peso.Peso / maximo) * ANCHO_BARRA_PESO));
  const color = variable.Atendible ? colores.serieSecundaria : colores.principal;
  const ambigua = VARIABLES_AMBIGUAS.includes(peso.Variable) ? '<span class="marca-ambigua">ambigua</span>' : "";
  return (
    `<div class="fila-peso${variable.Atendible ? "" : " de-contexto"}"><span class="nombre-peso vigilar">${escapar(variable.Etiqueta)}</span>` +
    `<svg width="${ANCHO_BARRA_PESO}" height="12" aria-hidden="true"><rect width="${ancho}" height="12" fill="${color}"/></svg>` +
    `<span class="num">${formatear(peso.Peso, 2)}</span><span>${ambigua}</span></div>`
  );
}

/**
 * Panel de pesos (D35) y de la prueba de sensibilidad (P6): K1 y K2 con y sin las 3 variables de momento ambiguo.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarPesos(datos, colores) {
  const pesos = datos.consultas.pesos
    .filter((fila) => fila.Modelo === "completo")
    .sort((a, b) => b.Peso - a.Peso)
    .slice(0, PESOS_VISIBLES);
  const maximo = pesos[0].Peso;
  const resumen = datos.consultas.resumen[0];
  const halladosSin = Math.round(metrica(datos, "sensibilidad", "K2", "prueba") * resumen.Abandonos);
  const muestra = (color) =>
    `<svg width="14" height="14" aria-hidden="true"><rect width="14" height="14" fill="${color}"/></svg>`;
  const celda = (modelo, clave, muestraMetrica) => {
    const valor = metrica(datos, modelo, clave, muestraMetrica);
    return clave === "K1" ? formatear(valor, 4) : porcentaje(valor);
  };
  const filaSensibilidad = (nombre, clave, muestraMetrica) =>
    `<tr><td>${nombre}</td><td class="num">${celda("logística", clave, muestraMetrica)}</td>` +
    `<td class="num fuerte">${celda("sensibilidad", clave, muestraMetrica)}</td></tr>`;
  const sensibilidad =
    `<div class="lado"><p class="rotulo-lado">¿Y sin pensión, deuda y beca?</p>` +
    `<p class="nota-lado">Las 3 marcadas «ambigua»: no se sabe cuándo se midieron (D1). El mismo modelo, sin ellas:</p>` +
    `<table class="tabla-lado"><thead><tr><th></th><th class="num">Con</th><th class="num">Sin</th></tr></thead><tbody>` +
    filaSensibilidad("PR-AUC, validación", "K1", "media de validación") +
    filaSensibilidad("PR-AUC, prueba", "K1", "prueba") +
    filaSensibilidad("Recall 15 %, validación", "K2", "media de validación") +
    filaSensibilidad("Recall 15 %, prueba", "K2", "prueba") +
    `</tbody></table><p class="nota-lado">Sin ellas, el modelo halla ${halladosSin} de los ${resumen.Abandonos} en la prueba, ` +
    `contra ${resumen.HalladosModelo} con ellas.</p></div>`;
  return caja(
    ZONA_PESOS,
    `<p class="titulo-panel">¿Qué mueve el puntaje?</p>` +
      `<p class="sub-panel">Peso: cuánto varía el aporte de la variable entre alumnos (desviación estándar, en el entrenamiento). ` +
      `Las ${PESOS_VISIBLES} de mayor peso, de ${resumen.NumeroVariables}</p>` +
      `<div class="leyenda leyenda-grafico"><span>${muestra(colores.serieSecundaria)}Atendible</span>` +
      `<span>${muestra(colores.principal)}${etiquetaContexto()}</span></div>` +
      `<div class="cuerpo-panel"><div class="pesos">${pesos.map((peso) => filaPeso(datos, peso, maximo, colores)).join("")}</div>${sensibilidad}</div>`,
    "panel",
  );
}

/**
 * El titular de la página 2: cuánto halla el modelo en la capacidad contra la regla y el azar, y K7 en las dos
 * muestras; si la lista es de la regla, lo dice.
 * @param {object} datos - datos.json.
 * @returns {string} el titular.
 */
function titular(datos) {
  const resumen = datos.consultas.resumen[0];
  const azar = enCapacidad(datos, "azar").Hallados;
  const k7 = (muestra) => metrica(datos, "logística", "K2", muestra) - metrica(datos, "regla", "K2", muestra);
  if (resumen.MetodoLista !== "modelo") {
    return `El modelo no pasó el umbral de ${puntos(UMBRAL_ENTRADA, 0)} sobre la regla: la lista es de la regla simple`;
  }
  return (
    `Con ${resumen.Capacidad} llamadas, el modelo halla ${resumen.HalladosModelo} de ${resumen.Abandonos} abandonos, ` +
    `la regla ${resumen.HalladosRegla} y el azar ${formatear(azar, 1)}: ${puntos(k7("media de validación"))} de ventaja en ` +
    `validación y ${puntos(k7("prueba"))} en la prueba`
  );
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL; la página no se filtra por carrera.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarModelo(datos, estado, colores) {
  return {
    titular: titular(datos),
    contenido:
      dibujarCaptura(datos, colores) +
      dibujarCalibracion(datos, colores) +
      dibujarGrupos(datos, colores) +
      dibujarPesos(datos, colores),
  };
}
