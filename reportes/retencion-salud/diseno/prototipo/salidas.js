// Propósito : dibuja la página «Salidas de personal»: la columna de resumen, las salidas de cada servicio con su acción
//             en la misma fila y los motivos.
// Entradas  : los datos indexados y el estado de la URL.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  HOSPITAL,
  MESES,
  MINIMO,
  SIN_CONCLUSION,
  caja,
  chip,
  conSigno,
  encabezado,
  enlace,
  enteroConSigno,
  escapar,
  escribirSoles,
  formatear,
  leerCelda,
  leerPar,
  restarMeses,
} from "./comun.js";
import {
  contar,
  elegirAccion,
  elegirMotivosMayores,
  nombrarFiltro,
  nombrarResponsable,
  repartirServicios,
  subtituloMotivos,
  subtituloServicios,
  titularSalidas,
} from "./textos.js";

const PAGINA = "p1";
const ZONAS = {
  resumen: { x: 112, y: 128, w: 360, h: 916 },
  servicios: { x: 496, y: 128, w: 1400, h: 916 },
  motivos: { x: 1196, y: 454, w: 700, h: 590 },
};
const TOPE_ROTACION = 15;
const MESES_SERIE = 12;
const SERIE = { ancho: 304, alto: 52 };
// Los puntos unidos usan la misma escala en todo mes: la salida más alta de un servicio es 33.
const PUNTOS = { ancho: 340, alto: 74, margen: 30, escala: 35 };

// Columna de resumen

/**
 * La rotación de los últimos 12 cierres con el tope punteado.
 * @param {object[]} celdas - una celda por cierre, en orden.
 * @returns {string} el SVG con el primer y el último mes.
 */
function dibujarSerie(celdas) {
  const valores = celdas.map((celda) => celda.Rotacion);
  const minimo = Math.min(...valores, TOPE_ROTACION);
  const rango = Math.max(...valores, TOPE_ROTACION) - minimo;
  const ubicarY = (valor) => 6 + (1 - (valor - minimo) / rango) * (SERIE.alto - 12);
  const puntos = valores.map((valor, indice) => [
    4 + (indice * (SERIE.ancho - 8)) / (valores.length - 1),
    ubicarY(valor),
  ]);
  const [x, y] = puntos[puntos.length - 1];
  const nombrar = ({ Cierre }) => `${MESES[(Cierre % 100) - 1].slice(0, 3)}. ${Math.floor(Cierre / 100)}`;
  return (
    `<svg class="serie" width="${SERIE.ancho}" height="${SERIE.alto + 20}" role="img" aria-label="Rotación de los últimos 12 meses y tope">` +
    `<line class="tope" x1="4" x2="${SERIE.ancho - 4}" y1="${ubicarY(TOPE_ROTACION)}" y2="${ubicarY(TOPE_ROTACION)}"/>` +
    `<polyline points="${puntos.map((punto) => punto.map((valor) => valor.toFixed(1)).join(",")).join(" ")}"/>` +
    `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5"/>` +
    `<text x="4" y="${SERIE.alto + 15}">${nombrar(celdas[0])}</text>` +
    `<text x="${SERIE.ancho - 4}" y="${SERIE.alto + 15}" text-anchor="end">${nombrar(celdas[celdas.length - 1])}</text></svg>`
  );
}

/**
 * Una cifra de la columna de resumen.
 * @param {string} nombre - el indicador.
 * @param {string} cifra - la cifra ya escrita, con su unidad.
 * @param {string[]} detalles - lo que va debajo: chip, nota o serie.
 * @returns {string} el marcado.
 */
function armarCifra(nombre, cifra, detalles) {
  return `<section class="cifra-resumen"><p class="nombre">${nombre}</p>${cifra}${detalles.join("")}</section>`;
}

/**
 * La rotación, con su tope y su serie, o la marca de grupo chico.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarRotacion(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  if (actual.DotacionPromedio < MINIMO.dotacion) {
    return armarCifra("Rotación", `<p class="nota">${SIN_CONCLUSION}</p>`, []);
  }
  const lado = actual.Rotacion > TOPE_ROTACION ? "Sobre el" : "Dentro del";
  const detalles = [`<p class="nota">${lado} tope de ${TOPE_ROTACION} %</p>`];
  if (previa.DotacionPromedio >= MINIMO.dotacion) {
    detalles.unshift(chip(conSigno(actual.Rotacion - previa.Rotacion), " puntos"));
  }
  const celdas = Array.from({ length: MESES_SERIE }, (_, indice) =>
    leerCelda(datos, { ...estado, cierre: restarMeses(estado.cierre, MESES_SERIE - 1 - indice) }),
  );
  if (celdas.every((celda) => celda.DotacionPromedio >= MINIMO.dotacion)) {
    detalles.push(dibujarSerie(celdas));
  }
  return armarCifra("Rotación", `<p class="cifra">${formatear(actual.Rotacion)}<small>%</small></p>`, detalles);
}

/**
 * La columna de resumen.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarResumen(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const costo = escribirSoles(actual.Costo);
  const cambio = actual.Costo - previa.Costo;
  const escrito = escribirSoles(Math.abs(cambio));
  const cambioCosto = cambio === 0 ? "0" : `${cambio > 0 ? "+" : "−"}${escrito.cifra} ${escrito.unidad}`;
  const cifras = [
    armarCifra("Salidas", `<p class="cifra mayor">${actual.Salidas}</p>`, [
      chip(enteroConSigno(actual.Salidas - previa.Salidas)),
    ]),
    armarRotacion(datos, estado),
    armarCifra("Salidas en el primer año", `<p class="cifra">${actual.SalidasPrimerAnio}</p>`, [
      chip(enteroConSigno(actual.SalidasPrimerAnio - previa.SalidasPrimerAnio)),
      `<p class="nota">De ${contar(actual.Salidas, "salida")}</p>`,
    ]),
    armarCifra("Costo estimado de reemplazo", `<p class="cifra">${costo.cifra}<small>${costo.unidad}</small></p>`, [
      chip(cambioCosto),
      '<p class="nota">Selección, sobretiempo e inducción, en soles</p>',
    ]),
  ];
  return caja(ZONAS.resumen, `<h2>Indicadores clave</h2>${cifras.join("")}`, "resumen");
}

// Salidas por servicio

/**
 * Las salidas del año pasado y las actuales de un servicio, unidas por una línea.
 * @param {number} previas - salidas del año anterior.
 * @param {number} actuales - salidas de la ventana.
 * @returns {string} el SVG; sin cambio, un solo punto con su cifra.
 */
function dibujarPuntos(previas, actuales) {
  const ubicarX = (valor) => PUNTOS.margen + (valor * (PUNTOS.ancho - 2 * PUNTOS.margen)) / PUNTOS.escala;
  const y = PUNTOS.alto / 2;
  const [desde, hasta] = [ubicarX(previas), ubicarX(actuales)];
  const sube = actuales >= previas;
  const rotular = (x, valor, clase, aLaDerecha) =>
    `<text class="${clase}" x="${x + (aLaDerecha ? 13 : -13)}" y="${y + 5}" text-anchor="${aLaDerecha ? "start" : "end"}">${valor}</text>`;
  return (
    `<svg width="${PUNTOS.ancho}" height="${PUNTOS.alto}" aria-hidden="true">` +
    `<line class="guia-fila" x1="${ubicarX(0)}" x2="${ubicarX(PUNTOS.escala)}" y1="${y}" y2="${y}"/>` +
    `<line class="tramo" x1="${desde}" x2="${hasta}" y1="${y}" y2="${y}"/>` +
    (previas === actuales ? "" : `<circle class="punto-previo" cx="${desde}" cy="${y}" r="6"/>`) +
    (previas === actuales ? "" : rotular(desde, previas, "dato-previo", !sube)) +
    `<circle class="punto-actual" cx="${hasta}" cy="${y}" r="7.5"/>${rotular(hasta, actuales, "dato-actual", sube)}</svg>`
  );
}

/**
 * La rotación de una fila, o su marca si la dotación es menor que el mínimo.
 * @param {object} celda - los indicadores.
 * @returns {string} el texto.
 */
function escribirRotacion(celda) {
  return celda.DotacionPromedio < MINIMO.dotacion ? "Grupo chico" : `${formatear(celda.Rotacion)} %`;
}

/**
 * La acción de un servicio en foco.
 * @param {object} celda - los indicadores.
 * @returns {string} el marcado: acción, responsable y evidencia.
 */
function armarAccion(celda) {
  const { accion, responsable, evidencia, parte } = elegirAccion(celda);
  return (
    `<span class="accion"><span><b data-prosa>${escapar(accion)}</b><span class="responsable">${escapar(responsable)}</span></span>` +
    `<span class="evidencia">${escapar(evidencia)}<span class="pista"><i class="barra mayor" style="width:${100 * parte}%"></i></span></span></span>`
  );
}

/**
 * La fila de un servicio: un clic lo elige y otro lo quita.
 * @param {object} fila - de ordenarServicios.
 * @param {boolean} esFoco - si lleva acción.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarFila(fila, esFoco, estado) {
  const { servicio, nombre, deMas, actual } = fila;
  const esElegido = estado.servicio === servicio;
  const clases = [
    "fila-servicio",
    esFoco ? "foco" : "",
    esElegido ? "elegida" : "",
    estado.servicio && !esElegido ? "atenuada" : "",
  ];
  return (
    `<a class="${clases.filter(Boolean).join(" ")}" href="${enlace(estado, { servicio: esElegido ? 0 : servicio }, PAGINA)}">` +
    `<b class="nombre">${escapar(nombre)}</b>${dibujarPuntos(actual.Salidas - deMas, actual.Salidas)}` +
    `<span class="num de-mas">${enteroConSigno(deMas)}</span><span class="num">${escribirRotacion(actual)}</span>` +
    `${esFoco ? armarAccion(actual) : ""}</a>`
  );
}

/**
 * Las salidas por servicio, con el total del hospital al final.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarServicios(datos, estado) {
  const { foco, resto } = repartirServicios(datos, estado);
  const { actual, previa } = leerPar(datos, { ...estado, servicio: 0 });
  const filas = [
    ...foco.map((fila) => armarFila(fila, true, estado)),
    ...resto.map((fila) => armarFila(fila, false, estado)),
  ];
  const cabeza =
    '<div class="cabeza-servicios"><span>Servicio</span><span class="centro">Salidas</span><span class="num">Cambio</span>' +
    `<span class="num">Rotación</span><span class="accion"><span>Acción y responsable</span><span>Por qué esa acción</span></span></div>`;
  const sinAccion = foco.length
    ? ""
    : '<p class="sin-accion">Ningún servicio con 10 salidas o más sube vs el año pasado.</p>';
  const total =
    `<div class="fila-servicio total${estado.servicio ? " atenuada" : ""}"><b class="nombre">${HOSPITAL}</b>` +
    `<span class="centro">${previa.Salidas} a ${actual.Salidas}</span>` +
    `<span class="num de-mas">${enteroConSigno(actual.Salidas - previa.Salidas)}</span><span class="num">${escribirRotacion(actual)}</span></div>`;
  const titulo = encabezado(
    `Salidas por servicio${nombrarFiltro(datos, { ...estado, servicio: 0 })}`,
    { texto: subtituloServicios(datos, estado), esLectura: true },
    [
      ["hueca", "Año pasado"],
      ["llena", "Actual"],
    ],
  );
  return caja(ZONAS.servicios, titulo + cabeza + sinAccion + filas.join("") + total, "seccion servicios");
}

// Motivos

/**
 * Los motivos de salida, o solo el total cuando son menos de 10: con 1 o 2 personas, el motivo las señalaría.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el marcado.
 */
function armarMotivos(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const esVisible = actual.Salidas >= MINIMO.salidas;
  const esComparable = previa.Salidas >= MINIMO.salidas;
  const titulo = encabezado(
    `Motivos de salida${nombrarFiltro(datos, estado)}`,
    { texto: subtituloMotivos(datos, estado), esLectura: esVisible },
    esVisible && esComparable ? [["raya", "Año pasado"]] : [],
  );
  if (!esVisible) {
    const unidad = actual.Salidas === 1 ? "salida" : "salidas";
    const total = `<div class="motivos-chico"><b>${actual.Salidas}</b><span>${unidad}</span><p>${SIN_CONCLUSION}</p></div>`;
    return caja(ZONAS.motivos, titulo + total, "seccion");
  }
  const maximo = Math.max(...actual.Motivos, ...(esComparable ? previa.Motivos : []));
  const mayores = elegirMotivosMayores(datos, actual);
  const filas = datos.motivos
    .map((motivo, indice) => ({ ...motivo, cantidad: actual.Motivos[indice], antes: previa.Motivos[indice] }))
    .sort((a, b) => b.cantidad - a.cantidad || a.IdMotivo - b.IdMotivo)
    .map(({ IdMotivo, NombreMotivo, Responsable, cantidad, antes }) => {
      const raya = esComparable ? `<i class="raya-previa" style="left:${(100 * antes) / maximo}%"></i>` : "";
      const cambio = esComparable ? `<span class="num">${enteroConSigno(cantidad - antes)}</span>` : "<span></span>";
      return (
        `<div class="fila-motivo"><b class="nombre">${escapar(NombreMotivo)}</b>` +
        `<span class="pista"><i class="barra${mayores.includes(IdMotivo) ? " mayor" : ""}" style="width:${(100 * cantidad) / maximo}%"></i>${raya}</span>` +
        `<b class="num">${cantidad}</b>${cambio}<span class="quien">${escapar(nombrarResponsable(Responsable))}</span></div>`
      );
    });
  return caja(ZONAS.motivos, titulo + filas.join(""), "seccion");
}

/**
 * Dibuja la página «Salidas de personal».
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarSalidas(datos, estado) {
  return {
    titular: titularSalidas(datos, estado),
    contenido: armarResumen(datos, estado) + armarServicios(datos, estado) + armarMotivos(datos, estado),
  };
}
