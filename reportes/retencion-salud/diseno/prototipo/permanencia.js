// Propósito : dibuja la página «Permanencia y reemplazo»: la curva del personal nuevo o sus marcas si el grupo es chico,
//             las cifras de reemplazo y la tabla por servicio.
// Entradas  : los datos indexados y el estado de la URL.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  HOSPITAL,
  MINIMO,
  SIN_CONCLUSION,
  caja,
  chip,
  conSigno,
  encabezado,
  enlace,
  escapar,
  fecharCierre,
  formatear,
  leerCelda,
  leerPar,
} from "./comun.js";
import { compararEstandar, nombrarFiltro, subtituloPermanencia, subtituloTabla, titularPermanencia } from "./textos.js";

const PAGINA = "p2";
const ZONAS = {
  curva: { x: 112, y: 128, w: 1180, h: 440 },
  reemplazo: { x: 1316, y: 128, w: 580, h: 440 },
  tabla: { x: 112, y: 592, w: 1784, h: 452 },
};
const CURVA = { ancho: 1180, alto: 374, izquierda: 44, derecha: 64, arriba: 14, abajo: 30, piso: 50 };
const MES_FINAL = 12;
const MES_PRIMER_CONTRATO = 6;
const MESES_CON_ROTULO = [3, MES_FINAL];
const MESES_EN_MARCAS = [3, 6, MES_FINAL];
const MARCAS_EJE_Y = [100, 90, 80, 70, 60, 50];
const MARCAS_EJE_X = [
  [0, "Ingreso"],
  [3, "3 meses"],
  [6, "6 meses"],
  [9, "9 meses"],
  [MES_FINAL, "12 meses"],
];
const BANDAS = ["1 a 30 días", "31 a 60 días", "61 a 90 días"];
const ESTANDAR_DIAS = 45;
const ESCALA_DIAS = 60;
// Hasta esta mezcla, el número en tinta pasa AA sobre el ciruela.
const INTENSIDAD_MAXIMA = 40;

// Permanencia

const ubicarX = (mes) => CURVA.izquierda + (mes * (CURVA.ancho - CURVA.izquierda - CURVA.derecha)) / MES_FINAL;
const ubicarY = (valor) =>
  CURVA.arriba + ((100 - valor) * (CURVA.alto - CURVA.arriba - CURVA.abajo)) / (100 - CURVA.piso);

/**
 * Una serie de la curva con sus puntos y sus rótulos.
 * @param {{nombre: string, clase: string, celda: object, desfase: number}} serie - qué se dibuja; el desfase separa el
 *   rótulo de la línea.
 * @returns {string} el marcado SVG.
 */
function dibujarLinea({ nombre, clase, celda, desfase }) {
  const valores = celda.Siguen.map((siguen) => (100 * siguen) / celda.Ingresos);
  const linea = valores.map((valor, mes) => `${ubicarX(mes).toFixed(1)},${ubicarY(valor).toFixed(1)}`).join(" ");
  const puntos = valores
    .map(
      (valor, mes) =>
        `<circle class="punto-curva" cx="${ubicarX(mes).toFixed(1)}" cy="${ubicarY(valor).toFixed(1)}" r="4.5">` +
        `<title>${nombre}, mes ${mes}: ${formatear(valor)} de cada 100</title></circle>`,
    )
    .join("");
  const rotulos = MESES_CON_ROTULO.map((mes) => {
    const esFinal = mes === MES_FINAL;
    const x = ubicarX(mes) + (esFinal ? 14 : 0);
    const y = ubicarY(valores[mes]) + (esFinal ? 6 : desfase);
    return `<text class="rotulo-curva" x="${x}" y="${y}" text-anchor="${esFinal ? "start" : "middle"}">${formatear(valores[mes])}</text>`;
  }).join("");
  return `<g class="${clase}"><polyline points="${linea}"/>${puntos}${rotulos}</g>`;
}

/**
 * La franja entre las 2 curvas: lo que se perdió o se ganó vs el grupo anterior.
 * @param {object} actual - la celda actual.
 * @param {object} previa - la del grupo anterior.
 * @returns {string} el polígono.
 */
function dibujarFranja(actual, previa) {
  const ubicar = (celda) =>
    celda.Siguen.map((siguen, mes) => `${ubicarX(mes)},${ubicarY((100 * siguen) / celda.Ingresos)}`);
  return `<polygon class="franja" points="${[...ubicar(previa), ...ubicar(actual).reverse()].join(" ")}"/>`;
}

/**
 * La curva de permanencia, con el grupo anterior si también llega al mínimo.
 * @param {object} actual - la celda actual.
 * @param {object} previa - la del grupo anterior.
 * @returns {string} el SVG.
 */
function dibujarCurva(actual, previa) {
  const esComparable = previa.Ingresos >= MINIMO.ingresos;
  const base = ubicarY(CURVA.piso);
  const horizontales = MARCAS_EJE_Y.map(
    (valor) =>
      `<line class="cuadricula" x1="${CURVA.izquierda}" x2="${ubicarX(MES_FINAL)}" y1="${ubicarY(valor)}" y2="${ubicarY(valor)}"/>` +
      `<text class="eje" x="${CURVA.izquierda - 10}" y="${ubicarY(valor) + 4}" text-anchor="end">${valor}</text>`,
  ).join("");
  const verticales = MARCAS_EJE_X.map(
    ([mes, texto]) => `<text class="eje" x="${ubicarX(mes)}" y="${base + 22}" text-anchor="middle">${texto}</text>`,
  ).join("");
  const xContrato = ubicarX(MES_PRIMER_CONTRATO);
  const contrato =
    `<line class="guia-contrato" x1="${xContrato}" x2="${xContrato}" y1="${ubicarY(100)}" y2="${base}"/>` +
    `<text class="eje" x="${xContrato + 8}" y="${base - 10}">Vence el primer contrato</text>`;
  const series = [{ nombre: "Grupo actual", clase: "serie-actual", celda: actual, desfase: 24 }];
  if (esComparable) {
    series.unshift({ nombre: "Grupo anterior", clase: "serie-previa", celda: previa, desfase: -14 });
  }
  return (
    `<svg class="curva" width="${CURVA.ancho}" height="${CURVA.alto}" role="img" aria-label="Cuántos de cada 100 ingresos siguen cada mes">` +
    `${horizontales}${verticales}${contrato}${esComparable ? dibujarFranja(actual, previa) : ""}${series.map(dibujarLinea).join("")}</svg>`
  );
}

/**
 * Un grupo de ingreso chico: una marca por persona a los 3, 6 y 12 meses, sin porcentaje ni curva.
 * @param {object} actual - la celda actual.
 * @param {object} previa - la del grupo anterior.
 * @returns {string} el marcado.
 */
function dibujarMarcas(actual, previa) {
  return MESES_EN_MARCAS.map((mes) => {
    const siguen = actual.Siguen[mes];
    const marcas = Array.from(
      { length: actual.Ingresos },
      (_, indice) => `<i class="${indice < siguen ? "sigue" : "salio"}"></i>`,
    ).join("");
    return (
      `<div class="fila-siguen"><b>A los ${mes} meses</b><span class="marcas">${marcas}</span>` +
      `<b class="cuantos">${siguen} de ${actual.Ingresos}</b>` +
      `<span class="previo">Grupo anterior: ${previa.Siguen[mes]} de ${previa.Ingresos}</span></div>`
    );
  }).join("");
}

/**
 * El bloque de permanencia.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarPermanencia(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const esChico = actual.Ingresos < MINIMO.ingresos;
  const claves = [["linea-actual", "Grupo actual"]];
  if (previa.Ingresos >= MINIMO.ingresos) {
    claves.unshift(["linea-previa", "Grupo anterior"]);
  }
  const clavesChico = [
    ["llena", "Sigue"],
    ["hueca", "Salió"],
  ];
  const titulo = encabezado(
    `Permanencia del personal nuevo${nombrarFiltro(datos, estado)}`,
    { texto: subtituloPermanencia(datos, estado) },
    esChico ? clavesChico : [["", "De cada 100 ingresos, cuántos siguen"], ...claves],
  );
  return caja(
    ZONAS.curva,
    titulo + (esChico ? dibujarMarcas(actual, previa) : dibujarCurva(actual, previa)),
    "seccion",
  );
}

// Reemplazo

/**
 * Los días para cubrir una plaza, o cuántas se cubrieron si no alcanzan para un promedio.
 * @param {object} actual - la celda actual.
 * @param {object} previa - la del año anterior.
 * @returns {string} el marcado de la cifra.
 */
function armarDias(actual, previa) {
  if (actual.PlazasCubiertas < MINIMO.cubiertas) {
    return `<p class="cifra texto">${contarCubiertas(actual)}</p><p class="nota">${SIN_CONCLUSION}</p>`;
  }
  const cambio =
    previa.PlazasCubiertas >= MINIMO.cubiertas ? chip(conSigno(actual.DiasPromedio - previa.DiasPromedio)) : "";
  return (
    `<p class="cifra">${formatear(actual.DiasPromedio)}</p>${cambio}` +
    `<p class="nota">${compararEstandar(actual.DiasPromedio)}</p>`
  );
}

/**
 * Cuántas plazas se cubrieron.
 * @param {object} celda - los indicadores.
 * @returns {string} «9 cubiertas».
 */
function contarCubiertas(celda) {
  return `${celda.PlazasCubiertas} ${celda.PlazasCubiertas === 1 ? "cubierta" : "cubiertas"}`;
}

/**
 * El bloque de reemplazo: plazas, días y contratos por vencer en 3 bandas.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarReemplazo(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const cifras = [
    [
      "Plazas por cubrir",
      `<p class="cifra">${actual.PlazasAbiertas}</p><p class="nota">Al ${fecharCierre(estado.cierre)}</p>`,
    ],
    ["Días para cubrir una plaza", armarDias(actual, previa)],
    [
      "Contratos por vencer",
      `<p class="cifra">${actual.ContratosPorVencer}</p><p class="nota">En los próximos 90 días</p>`,
    ],
  ]
    .map(([nombre, detalle]) => `<div class="cifra-reemplazo"><p class="nombre">${nombre}</p>${detalle}</div>`)
    .join("");
  const maximo = Math.max(...actual.Vencen, 1);
  const bandas = BANDAS.map(
    (banda, indice) =>
      `<div class="banda-vence"><span>${banda}</span><span class="pista"><i class="barra mayor" style="width:${(100 * actual.Vencen[indice]) / maximo}%"></i></span>` +
      `<b class="num">${actual.Vencen[indice]}</b></div>`,
  ).join("");
  const titulo = `<h2>Reemplazo de personal${escapar(nombrarFiltro(datos, estado))}</h2>`;
  return caja(ZONAS.reemplazo, titulo + cifras + bandas, "seccion");
}

// Tabla por servicio

/**
 * Los días de una fila: una barra vs la raya del estándar, o el conteo si no alcanza para un promedio.
 * @param {object} celda - los indicadores.
 * @returns {string} el marcado.
 */
function armarBarraDias(celda) {
  if (celda.PlazasCubiertas < MINIMO.cubiertas) {
    return `<span class="dias"><span class="suave">${contarCubiertas(celda)}</span></span>`;
  }
  const ancho = (100 * celda.DiasPromedio) / ESCALA_DIAS;
  return (
    `<span class="dias"><span class="pista"><i class="barra" style="width:${ancho}%"></i>` +
    `<i class="estandar" style="left:${(100 * ESTANDAR_DIAS) / ESCALA_DIAS}%"></i></span><b class="num">${formatear(celda.DiasPromedio)}</b></span>`
  );
}

/**
 * Una fila de la tabla.
 * @param {string} nombre - el servicio o el hospital.
 * @param {object} celda - los indicadores.
 * @param {number} maximo - la cantidad de salidas con el color más intenso; 0 deja la fila sin color.
 * @returns {string} las celdas de la fila.
 */
function armarCeldas(nombre, celda, maximo) {
  const tramos = celda.Tramos.map((cantidad) => {
    const mezcla = maximo ? Math.round((INTENSIDAD_MAXIMA * cantidad) / maximo) : 0;
    const fondo = maximo ? ` style="background:color-mix(in srgb, var(--accion) ${mezcla}%, var(--panel))"` : "";
    return `<span class="tramo-celda"${fondo}>${cantidad}</span>`;
  }).join("");
  const vencen = celda.Vencen.map((cantidad) => `<span class="num">${cantidad}</span>`).join("");
  return (
    `<b class="nombre">${escapar(nombre)}</b>${tramos}<span class="num plazas">${celda.PlazasAbiertas}</span>` +
    `${armarBarraDias(celda)}${vencen}<b class="num">${celda.ContratosPorVencer}</b>`
  );
}

/**
 * La tabla de los servicios, con el hospital al final.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarTabla(datos, estado) {
  const filas = datos.servicios.map(({ IdServicio, NombreServicio }) => ({
    servicio: IdServicio,
    nombre: NombreServicio,
    celda: leerCelda(datos, { ...estado, servicio: IdServicio }),
  }));
  const maximo = Math.max(...filas.flatMap(({ celda }) => celda.Tramos), 1);
  const cuerpo = filas
    .map(({ servicio, nombre, celda }) => {
      const esElegido = estado.servicio === servicio;
      const clase = esElegido ? " elegida" : estado.servicio ? " atenuada" : "";
      const destino = enlace(estado, { servicio: esElegido ? 0 : servicio }, PAGINA);
      return `<a class="fila-tabla${clase}" href="${destino}">${armarCeldas(nombre, celda, maximo)}</a>`;
    })
    .join("");
  const total = armarCeldas(HOSPITAL, leerCelda(datos, { ...estado, servicio: 0 }), 0);
  const cabeza =
    '<div class="cabeza-grupos"><span></span><span class="grupo-tramos">Salidas según tiempo en el hospital</span><span class="grupo-plazas">Plazas</span>' +
    '<span class="grupo-contratos">Contratos por vencer, en días</span></div>' +
    '<div class="cabeza-tabla"><span>Servicio</span><span class="centro">Hasta 3 meses</span><span class="centro">3 a 12 meses</span>' +
    '<span class="centro">1 a 3 años</span><span class="centro">Más de 3 años</span><span class="num plazas">Por cubrir</span>' +
    `<span class="dias"><span>Días para cubrirlas, vs ${ESTANDAR_DIAS} de estándar</span></span><span class="num">1 a 30</span><span class="num">31 a 60</span>` +
    '<span class="num">61 a 90</span><span class="num">Total</span></div>';
  const titulo = encabezado(
    `Salidas, plazas y contratos por servicio${nombrarFiltro(datos, { ...estado, servicio: 0 })}`,
    {
      texto: subtituloTabla(datos, estado),
      esLectura: true,
    },
  );
  const claseTotal = `fila-tabla total${estado.servicio ? " atenuada" : ""}`;
  return caja(ZONAS.tabla, `${titulo}${cabeza}${cuerpo}<div class="${claseTotal}">${total}</div>`, "seccion");
}

/**
 * Dibuja la página «Permanencia y reemplazo».
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarPermanencia(datos, estado) {
  return {
    titular: titularPermanencia(datos, estado),
    contenido: armarPermanencia(datos, estado) + armarReemplazo(datos, estado) + armarTabla(datos, estado),
  };
}
