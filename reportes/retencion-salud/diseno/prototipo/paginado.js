// Propósito : arma el paginado «Contratos por vencer»: una fila por contrato, agrupada por servicio con su subtotal.
// Entradas  : prototipo/datos.json y los tokens del reporte.
// Salidas   : la tabla en el documento, lista para imprimir en A4 horizontal; el navegador pone el número de página.

import { escapar, fecharCierre, leerColores, leerJson } from "./comun.js";

const CIERRE = 202609;
const PLAZO_DIAS = 90;
const PRIMERA_BANDA = 30;
const COLUMNAS = ["Vencimiento", "Días que faltan", "Código", "Grupo", "Etapa", "Decisión si continúa"];
// El primer contrato dura 6 meses y se renueva una sola vez, por 12 (spec, sección 6).
const ETAPAS = {
  1: { etapa: "Primer contrato", decision: "Renovar por 12 meses" },
  2: { etapa: "Renovación", decision: "Pasar a indeterminado" },
};

/**
 * Cuántos contratos hay en una etapa.
 * @param {object[]} contratos - los contratos.
 * @param {number} numero - 1 o 2.
 * @returns {number} la cantidad.
 */
function contarEtapa(contratos, numero) {
  return contratos.filter(({ NumeroContrato }) => NumeroContrato === numero).length;
}

/**
 * Los contratos de un servicio, con su subtotal en la primera fila para que no se separen al cortar la hoja.
 * @param {string} servicio - el nombre.
 * @param {object[]} contratos - los del servicio, por vencimiento.
 * @returns {string} el marcado.
 */
function armarServicio(servicio, contratos) {
  const filas = contratos.map(({ Vencimiento, DiasQueFaltan, CodigoPersona, NombreGrupo, NumeroContrato }) => {
    const { etapa, decision } = ETAPAS[NumeroContrato];
    const clase = DiasQueFaltan <= PRIMERA_BANDA ? ' class="proximo"' : "";
    return (
      `<tr${clase}><td>${Vencimiento}</td><td class="num">${DiasQueFaltan}</td><td>${escapar(CodigoPersona)}</td>` +
      `<td>${escapar(NombreGrupo)}</td><td>${etapa}</td><td>${decision}</td></tr>`
    );
  });
  const unidad = contratos.length === 1 ? "contrato" : "contratos";
  return (
    `<tbody><tr class="servicio"><th colspan="4" scope="rowgroup">${escapar(servicio)}</th>` +
    `<td colspan="2">${contratos.length} ${unidad}</td></tr>${filas.join("")}</tbody>`
  );
}

/**
 * Arma el documento completo.
 * @param {object[]} contratos - los contratos por vencer, en el orden de la spec.
 * @returns {string} el marcado.
 */
function armarDocumento(contratos) {
  const servicios = Map.groupBy(contratos, ({ NombreServicio }) => NombreServicio);
  const proximos = contratos.filter(({ DiasQueFaltan }) => DiasQueFaltan <= PRIMERA_BANDA).length;
  const cuerpo = [...servicios].map(([servicio, filas]) => armarServicio(servicio, filas)).join("");
  const total =
    `<tbody class="total"><tr><th colspan="4" scope="row">Hospital</th>` +
    `<td colspan="2">${contratos.length} contratos: ${contarEtapa(contratos, 1)} por renovar y ` +
    `${contarEtapa(contratos, 2)} por pasar a indeterminado</td></tr></tbody>`;
  return (
    "<header><div><h1>Contratos por vencer</h1><p>Retención de enfermería de Arvenia</p></div>" +
    `<p class="titular">En los próximos ${PLAZO_DIAS} días vencen ${contratos.length} contratos, ${proximos} de ellos en los primeros ${PRIMERA_BANDA}</p></header>` +
    `<p class="contexto">Información al ${fecharCierre(CIERRE)}. Solo personas que siguen en el hospital. La barra marca los que vencen en ${PRIMERA_BANDA} días o menos. ` +
    "<b>Uso interno: identifica a personas por su código.</b></p>" +
    `<table><thead><tr>${COLUMNAS.map((columna, indice) => `<th scope="col"${indice === 1 ? ' class="num"' : ""}>${columna}</th>`).join("")}</tr></thead>${cuerpo}${total}</table>`
  );
}

/**
 * Lee los datos y pinta el documento, o el error a la vista.
 */
async function iniciar() {
  const documento = document.getElementById("documento");
  try {
    const [datos, tokens] = await Promise.all([leerJson("prototipo/datos.json"), leerJson("tokens.json")]);
    for (const [nombre, valor] of Object.entries(leerColores(tokens))) {
      document.documentElement.style.setProperty(`--${nombre}`, valor);
    }
    documento.innerHTML = armarDocumento(datos.consultas.contratos);
  } catch (error) {
    documento.innerHTML = `<p class="error-carga">${escapar(error.message)}</p>`;
  }
}

iniciar();
