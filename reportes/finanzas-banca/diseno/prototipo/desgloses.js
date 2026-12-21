// Propósito : dibuja el reverso de cada lectura de la página 1, que aparece al pasar el mouse o con el teclado: la
//             diferencia con el plan de cada producto o rubro, con su barra, y una segunda diferencia de contraste.
// Entradas  : datos.json (cartera_producto y resultado) y el mes elegido.
// Salidas   : el título y las filas de cada desglose, y su marcado.

import { PRODUCTOS, brechaLinea, conSigno, escapar, faltaDesembolsos, fila, serieMensual } from "./comun.js";

const ORDEN_INGRESOS = 1;
const ORDEN_PROVISIONES = 4;
const RUBROS = [
  { orden: 7, nombre: "Personal" },
  { orden: 8, nombre: "Gastos generales" },
  { orden: 9, nombre: "Depreciación" },
];
const BARRA = { ancho: 76, alto: 12 };
const ANCHO_MINIMO_BARRA = 1;

/**
 * El saldo promedio de un producto menos el del plan, de enero al mes.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {string} producto - el producto.
 * @returns {number} la diferencia, en millones.
 */
function brechaSaldo(datos, mes, producto) {
  const serie = serieMensual(datos, "cartera_producto", { Producto: producto }, mes);
  return serie.reduce((suma, punto) => suma + punto.Colocaciones - punto.ColocacionesPlan, 0) / serie.length;
}

/**
 * Volumen por producto: el saldo promedio vs el plan y los desembolsos vs la meta.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @returns {object} título, columnas y filas.
 */
export function desglosarVolumen(datos, mes) {
  const filas = PRODUCTOS.map((producto) => ({
    nombre: producto,
    valor: brechaSaldo(datos, mes, producto),
    contraste: -faltaDesembolsos(datos, mes, producto),
  }));
  return {
    titulo: "Saldo y desembolsos por producto",
    columnas: ["Saldo vs plan", "Desembolsos vs meta"],
    filas,
  };
}

/**
 * Riesgo por producto: las provisiones y los ingresos financieros vs el plan. Juntos dicen si lo que se ganó por
 * prestar compensa lo que se provisionó de más.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @returns {object} título, columnas y filas.
 */
export function desglosarRiesgo(datos, mes) {
  const filas = PRODUCTOS.map((producto) => ({
    nombre: producto,
    valor: brechaLinea(datos, mes, producto, ORDEN_PROVISIONES),
    contraste: brechaLinea(datos, mes, producto, ORDEN_INGRESOS),
  }));
  return {
    titulo: "Provisiones e ingresos por producto",
    columnas: ["Provisiones vs plan", "Ingresos vs plan"],
    filas,
  };
}

/**
 * Gastos por rubro: la diferencia vs el plan y vs el año pasado.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @returns {object} título, columnas y filas.
 */
export function desglosarGastos(datos, mes) {
  const filas = RUBROS.map(({ orden, nombre }) => {
    const linea = fila(datos, "resultado", { Mes: mes, Producto: null, Orden: orden });
    return {
      nombre,
      valor: linea.Ejecutado - linea.Plan,
      contraste: linea.Ejecutado - linea.AnioAnterior,
    };
  });
  return {
    titulo: "Gasto operativo por rubro",
    columnas: ["vs plan", "vs año pasado"],
    filas,
  };
}

/**
 * La barra de una diferencia, desde el cero del centro: a la derecha suma a la utilidad y a la izquierda resta.
 * @param {number} valor - la diferencia.
 * @param {number} maximo - la mayor diferencia del desglose, sin signo.
 * @returns {string} el SVG.
 */
function dibujarBarra(valor, maximo) {
  const centro = BARRA.ancho / 2;
  const largo = Math.max((Math.abs(valor) / (maximo || 1)) * centro, ANCHO_MINIMO_BARRA);
  return (
    `<svg width="${BARRA.ancho}" height="${BARRA.alto}" aria-hidden="true">` +
    `<rect class="${valor >= 0 ? "barra-bien" : "barra-falla"}" x="${valor >= 0 ? centro : centro - largo}" y="1" width="${largo}" height="${BARRA.alto - 2}"/>` +
    `<line class="eje-diferencia" x1="${centro}" y1="-3" x2="${centro}" y2="${BARRA.alto + 3}"/></svg>`
  );
}

/**
 * El marcado del reverso.
 * @param {object} desglose - título, columnas y filas.
 * @returns {string} el marcado.
 */
export function dibujarReverso({ titulo, columnas, filas }) {
  const maximo = Math.max(...filas.map(({ valor }) => Math.abs(valor)));
  const renglones = filas
    .map(
      ({ nombre, valor, contraste }) =>
        `<div class="fila-reverso"><span>${escapar(nombre)}</span>${dibujarBarra(valor, maximo)}` +
        `<span class="num fuerte">${conSigno(valor)}</span><span class="num">${conSigno(contraste)}</span></div>`,
    )
    .join("");
  return (
    `<div class="reverso"><p class="titulo-reverso">${escapar(titulo)}</p>` +
    `<div class="cabeza-reverso"><b>${escapar(columnas[0])}</b><b>${escapar(columnas[1])}</b></div>${renglones}</div>`
  );
}
