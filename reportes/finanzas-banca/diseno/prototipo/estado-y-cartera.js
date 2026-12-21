// Propósito : dibuja la página 2, estado de resultados y cartera: el estado de resultados con sus diferencias en
//             barras, la utilidad de cada mes con su ventaja acumulada sobre el plan, las 4 fotos de producto que
//             filtran, la morosidad y los desembolsos por producto y la cobertura del banco.
// Entradas  : datos.json (resultado, utilidad_mensual, cartera_producto y cierre), fotos/fotos.json, el mes y el
//             producto elegidos y los colores de los tokens.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  MESES,
  MESES_CORTOS,
  PRODUCTOS,
  brechaLinea,
  caja,
  chip,
  conSigno,
  elegirMayor,
  encabezado,
  enlace,
  escapar,
  faltaDesembolsos,
  fila,
  formatear,
  mayuscula,
  patronRayado,
} from "./comun.js";

const ENCABEZADO_ESTADO = { x: 136, y: 128, w: 1149.4, h: 56 };
const TABLA_ESTADO = { x: 136, y: 188, w: 1149.4, h: 494 };
const ENCABEZADO_MESES = { x: 136, y: 708, w: 1149.4, h: 56 };
const GRAFICO_MESES = { x: 136, y: 768, w: 1149.4, h: 252 };
const ENCABEZADO_PRODUCTOS = { x: 1309.3, y: 128, w: 562.7, h: 56 };
const FOTOS = { x: 1309.3, y: 192, w: 269.3, h: 122, separacionX: 24.1, separacionY: 12, columnas: 2 };
const ENCABEZADO_MORA = { x: 1309.3, y: 462, w: 562.7, h: 56 };
const TABLA_MORA = { x: 1309.3, y: 520, w: 562.7, h: 168 };
const ENCABEZADO_DESEMBOLSOS = { x: 1309.3, y: 708, w: 562.7, h: 56 };
const TABLA_DESEMBOLSOS = { x: 1309.3, y: 766, w: 562.7, h: 168 };
const COBERTURA = { x: 1309.3, y: 952, w: 562.7, h: 68 };
// Líneas del estado de resultados que se leen por su número de orden.
const ORDEN_MARGEN_BRUTO = 3;
const ORDEN_CONTRIBUCION = 10;
const ORDEN_UTILIDAD = 13;
const MEDIDA_DIFERENCIA = { ancho: 242, alto: 36, rotuloIzquierdo: 66, rotuloDerecho: 50, barra: 16 };
const MEDIDA_AVANCE = { ancho: 184, alto: 28 };
const MESES_ANIO = 12;
// Bajo el eje van el nombre del mes, su diferencia y la ventaja acumulada; arriba queda lugar para la cifra.
const TOPE_MESES = 22;
const BASE_MESES = 178;
const RENGLONES_MESES = { nombre: 22, delta: 42, regla: 50, ventaja: 68 };
const ANCHO_RENGLONES = 116;
const ANCHO_BARRA_MES = 40;
const DESPLAZAMIENTO_PLAN = 12;
const ALTO_MINIMO_BARRA = 1.5;
const SEPARACION_ROTULO = { arriba: 8, abajo: 16 };

// Las líneas que pueden restar vs el plan, por su número de orden. El impuesto queda fuera: sube porque el banco gana
// más, y no es un foco de gestión.
const LINEAS_QUE_RESTAN = {
  1: "Los ingresos financieros restan",
  2: "Los gastos financieros restan",
  4: "Las provisiones restan",
  6: "Los servicios restan",
  7: "Los gastos de personal restan",
  8: "Los gastos generales restan",
  9: "La depreciación resta",
  11: "Los otros ingresos y gastos restan",
};

// Estado de resultados

/**
 * Las 3 cifras de una línea del estado de resultados.
 * @param {object} linea - fila de la consulta resultado.
 * @returns {{previo: number, plan: number, real: number}} año pasado, plan y real.
 */
function cifrasDe(linea) {
  return { previo: linea.AnioAnterior, plan: linea.Plan, real: linea.Ejecutado };
}

/**
 * Combina las cifras de dos líneas.
 * @param {object} a - cifras de la primera.
 * @param {object} b - cifras de la segunda.
 * @param {number} signo - 1 para sumar, -1 para restar.
 * @returns {{previo: number, plan: number, real: number}} el resultado.
 */
function combinar(a, b, signo) {
  return { previo: a.previo + signo * b.previo, plan: a.plan + signo * b.plan, real: a.real + signo * b.real };
}

/**
 * Las 3 líneas que llevan de la contribución del producto a la utilidad del banco: lo que no se reparte se dice.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {string} producto - producto elegido.
 * @returns {object[]} las líneas de contexto.
 */
function armarConciliacion(datos, mes, producto) {
  const contribucion = (nombre) =>
    cifrasDe(fila(datos, "resultado", { Mes: mes, Producto: nombre, Orden: ORDEN_CONTRIBUCION }));
  const otros = PRODUCTOS.filter((nombre) => nombre !== producto)
    .map(contribucion)
    .reduce((suma, cifras) => combinar(suma, cifras, 1));
  const utilidad = cifrasDe(fila(datos, "resultado", { Mes: mes, Producto: null, Orden: ORDEN_UTILIDAD }));
  const sinRepartir = combinar(combinar(utilidad, otros, -1), contribucion(producto), -1);
  return [
    { nombre: "Los otros 3 productos", ...otros, esContexto: true },
    { nombre: "Gastos centrales, otros e impuesto", ...sinRepartir, esContexto: true },
    { nombre: "Utilidad neta del banco", ...utilidad, esContexto: true, esTotal: true },
  ];
}

/**
 * Las 13 líneas de la tabla: las del banco, o las del producto hasta su contribución y su paso a la utilidad.
 * @param {object} datos - datos.json.
 * @param {{mes: number, producto: string}} estado - estado de la URL.
 * @returns {object[]} las líneas en orden.
 */
function armarLineas(datos, { mes, producto }) {
  const propias = datos.consultas.resultado
    .filter((linea) => linea.Mes === mes && linea.Producto === (producto || null))
    .sort((a, b) => a.Orden - b.Orden)
    .map((linea) => ({ nombre: linea.Rubro, orden: linea.Orden, esTotal: linea.EsTotal, ...cifrasDe(linea) }));
  if (!producto) {
    return propias;
  }
  const hastaContribucion = propias.filter((linea) => linea.orden <= ORDEN_CONTRIBUCION);
  hastaContribucion[hastaContribucion.length - 1].nombre = `Contribución de ${producto}`;
  return hastaContribucion.concat(armarConciliacion(datos, mes, producto));
}

/**
 * La barra de una diferencia: a la derecha mejora la utilidad, a la izquierda la resta. Las líneas de contexto
 * llevan solo la cifra.
 * @param {number} delta - real menos referencia.
 * @param {{minimo: number, maximo: number}} escala - rango común a las dos columnas.
 * @param {boolean} esContexto - si la línea no es del producto elegido.
 * @returns {string} el SVG.
 */
function dibujarDiferencia(delta, escala, esContexto) {
  const { ancho, alto, rotuloIzquierdo, rotuloDerecho, barra } = MEDIDA_DIFERENCIA;
  const util = ancho - rotuloIzquierdo - rotuloDerecho;
  const x = (valor) => rotuloIzquierdo + ((valor - escala.minimo) / (escala.maximo - escala.minimo)) * util;
  const cero = x(0);
  const fin = esContexto ? cero : x(delta);
  const esMejor = delta >= 0;
  const marca = esContexto
    ? ""
    : `<rect class="${esMejor ? "barra-bien" : "barra-falla"}" x="${Math.min(cero, fin)}" y="${(alto - barra) / 2}" ` +
      `width="${Math.max(Math.abs(fin - cero), ALTO_MINIMO_BARRA)}" height="${barra}"/>`;
  return (
    `<svg width="${ancho}" height="${alto}" aria-hidden="true">` +
    `<line class="eje-diferencia" x1="${cero}" y1="0" x2="${cero}" y2="${alto}"/>${marca}` +
    `<text class="cifra-diferencia${esContexto ? " contexto" : ""}" x="${esMejor ? fin + 6 : fin - 6}" y="${alto / 2 + 4.5}" ` +
    `text-anchor="${esMejor ? "start" : "end"}">${conSigno(delta)}</text></svg>`
  );
}

/**
 * Una línea de la tabla.
 * @param {object} linea - elemento de armarLineas.
 * @param {{minimo: number, maximo: number}} escala - rango común a las dos columnas.
 * @returns {string} la fila.
 */
function filaEstado(linea, escala) {
  const clases = ["fila-estado", linea.esTotal ? "total" : "", linea.esContexto ? "contexto" : ""];
  const diferencias = [linea.plan, linea.previo]
    .map((referencia) => {
      const delta = linea.real - referencia;
      return (
        dibujarDiferencia(delta, escala, linea.esContexto) +
        `<span class="num razon">${conSigno((100 * delta) / Math.abs(referencia))} %</span>`
      );
    })
    .join("");
  return (
    `<div class="${clases.filter(Boolean).join(" ")}"><span class="nombre-linea">${escapar(linea.nombre)}</span>` +
    `<span class="num">${formatear(linea.previo)}</span><span class="num">${formatear(linea.plan)}</span>` +
    `<span class="num real">${formatear(linea.real)}</span>${diferencias}</div>`
  );
}

/**
 * La tabla del estado de resultados, con la misma escala en las dos columnas de diferencias.
 * @param {object[]} lineas - armarLineas.
 * @returns {string} el marcado.
 */
function dibujarEstado(lineas) {
  const deltas = lineas
    .filter((linea) => !linea.esContexto)
    .flatMap((linea) => [linea.real - linea.plan, linea.real - linea.previo]);
  const escala = { minimo: Math.min(0, ...deltas), maximo: Math.max(0, ...deltas) };
  const cabeza =
    '<div class="fila-estado cabeza-tabla"><span></span><span class="num">Año pasado</span><span class="num">Plan</span>' +
    '<span class="num">Real</span><span class="centro">Real vs plan</span><span class="num">%</span>' +
    '<span class="centro">Real vs año pasado</span><span class="num">%</span></div>';
  return caja(
    TABLA_ESTADO,
    cabeza + lineas.map((linea) => filaEstado(linea, escala)).join(""),
    "",
    'data-bloque="estado"',
  );
}

/**
 * La lectura del estado de resultados: la línea que más resta vs el plan. Con producto, dice qué no se reparte.
 * @param {object} datos - datos.json.
 * @param {{mes: number, producto: string}} estado - estado de la URL.
 * @returns {string} el subtítulo.
 */
function leerEstadoResultados(datos, { mes, producto }) {
  if (producto) {
    return "Los gastos centrales y el impuesto no se reparten.";
  }
  const resta = (orden) => -brechaLinea(datos, mes, null, Number(orden));
  const foco = elegirMayor(Object.keys(LINEAS_QUE_RESTAN), resta);
  return resta(foco) > 0
    ? `${LINEAS_QUE_RESTAN[foco]} ${formatear(resta(foco))} M vs el plan.`
    : "Ninguna línea resta vs el plan.";
}

// Utilidad de cada mes

/**
 * Una barra vertical entre el cero y un valor, hacia arriba o hacia abajo.
 * @param {number} x - borde izquierdo.
 * @param {number} valor - el valor.
 * @param {(valor: number) => number} altura - escala vertical.
 * @param {string} atributos - clase o relleno.
 * @returns {string} el rectángulo.
 */
function barraMes(x, valor, altura, atributos) {
  const arriba = Math.min(altura(valor), altura(0));
  const alto = Math.max(Math.abs(altura(valor) - altura(0)), ALTO_MINIMO_BARRA);
  return `<rect ${atributos} x="${x}" y="${arriba}" width="${ANCHO_BARRA_MES}" height="${alto}"/>`;
}

/**
 * Lo que se dibuja de cada mes: real hasta el mes elegido y, desde el siguiente, la proyección si el banco ya la
 * publicó; si no, solo el plan.
 * @param {object} punto - fila de utilidad_mensual.
 * @param {number} mes - mes elegido.
 * @param {boolean} tieneProyeccion - si el mes elegido ya trae proyección.
 * @returns {{valor: number|null, plan: number, tipo: string}} el valor, su plan y su tipo.
 */
function clasificarMes(punto, mes, tieneProyeccion) {
  if (punto.Mes <= mes) {
    return { valor: punto.Ejecutado, plan: punto.Plan, tipo: "real" };
  }
  return { valor: tieneProyeccion ? punto.Forecast : null, plan: punto.Plan, tipo: "proyeccion" };
}

/**
 * La cifra de un mes: sobre sus barras o, si es negativa, bajo ellas.
 * @param {{valor: number|null, plan: number}} punto - el mes.
 * @param {number} centro - centro de la columna.
 * @param {(valor: number) => number} altura - escala vertical.
 * @returns {string} el texto SVG.
 */
function rotularMes(punto, centro, altura) {
  const cifra = punto.valor ?? punto.plan;
  const y =
    cifra < 0
      ? altura(Math.min(cifra, punto.plan)) + SEPARACION_ROTULO.abajo
      : altura(Math.max(cifra, punto.plan)) - SEPARACION_ROTULO.arriba;
  const clase = punto.valor === null ? "rotulo-mes suave" : "rotulo-mes";
  return `<text class="${clase}" x="${centro}" y="${y}" text-anchor="middle">${formatear(cifra)}</text>`;
}

/**
 * La columna de un mes: el plan en contorno y, si hay cifra, el real sólido o la proyección rayada con su diferencia.
 * @param {{valor: number|null, plan: number, tipo: string}} punto - el mes.
 * @param {number} centro - centro de la columna.
 * @param {(valor: number) => number} altura - escala vertical.
 * @returns {string} el marcado.
 */
function dibujarMes(punto, centro, altura) {
  const izquierda = centro - ANCHO_BARRA_MES / 2;
  if (punto.valor === null) {
    return barraMes(izquierda, punto.plan, altura, 'class="barra-plan"') + rotularMes(punto, centro, altura);
  }
  const mitad = DESPLAZAMIENTO_PLAN / 2;
  const relleno =
    punto.tipo === "real" ? 'class="barra-real"' : 'class="barra-proyeccion" fill="url(#rayado-proyeccion)"';
  const delta = punto.valor - punto.plan;
  return (
    barraMes(izquierda - mitad, punto.plan, altura, 'class="barra-plan"') +
    barraMes(izquierda + mitad, punto.valor, altura, relleno) +
    rotularMes(punto, centro, altura) +
    `<text class="delta-mes ${delta >= 0 ? "bien" : "falla"}" x="${centro}" y="${BASE_MESES + RENGLONES_MESES.delta}" text-anchor="middle">${conSigno(delta)}</text>`
  );
}

/**
 * La ventaja acumulada sobre el plan de cada mes con cifra: la suma de las diferencias desde enero.
 * @param {object[]} puntos - clasificarMes de enero a diciembre.
 * @returns {number[]} un valor por mes, hasta el último con real o proyección.
 */
function acumularVentaja(puntos) {
  let acumulado = 0;
  return puntos
    .filter((punto) => punto.valor !== null)
    .map((punto) => {
      acumulado += punto.valor - punto.plan;
      return acumulado;
    });
}

/**
 * Los renglones bajo el eje: el nombre de cada uno y la ventaja acumulada de cada mes; la proyectada va en gris.
 * @param {object[]} puntos - clasificarMes de enero a diciembre.
 * @param {(indice: number) => number} centrar - centro de la columna de un mes.
 * @returns {string} el marcado.
 */
function dibujarVentaja(puntos, centrar) {
  const y = BASE_MESES + RENGLONES_MESES.ventaja;
  const yRegla = BASE_MESES + RENGLONES_MESES.regla;
  const cifras = acumularVentaja(puntos)
    .map((ventaja, indice) => {
      const signo = ventaja >= 0 ? "bien" : "falla";
      const clase = puntos[indice].tipo === "real" ? signo : "suave";
      return `<text class="ventaja-mes ${clase}" x="${centrar(indice)}" y="${y}" text-anchor="middle">${conSigno(ventaja)}</text>`;
    })
    .join("");
  return (
    `<line class="regla-ventaja" x1="0" y1="${yRegla}" x2="${GRAFICO_MESES.w}" y2="${yRegla}"/>` +
    `<text class="eje" x="0" y="${BASE_MESES + RENGLONES_MESES.delta}">Mes vs plan</text>` +
    `<text class="eje fuerte" x="0" y="${y}">Ventaja acumulada</text>${cifras}`
  );
}

/**
 * Las 12 columnas del año sobre su línea de cero, con sus renglones debajo.
 * @param {object[]} puntos - clasificarMes de enero a diciembre.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function dibujarMeses(puntos, colores) {
  const valores = puntos.flatMap((punto) => [punto.plan, punto.valor ?? punto.plan]);
  const minimo = Math.min(0, ...valores);
  const maximo = Math.max(0, ...valores);
  // Con un mes negativo, su cifra va bajo la barra: la escala le deja lugar sobre el nombre del mes.
  const base = minimo < 0 ? BASE_MESES - SEPARACION_ROTULO.abajo : BASE_MESES;
  const altura = (valor) => base - ((valor - minimo) / (maximo - minimo)) * (base - TOPE_MESES);
  const ranura = (GRAFICO_MESES.w - ANCHO_RENGLONES) / MESES_ANIO;
  const centrar = (indice) => ANCHO_RENGLONES + ranura * (indice + 0.5);
  const columnas = puntos
    .map((punto, indice) => {
      const centro = centrar(indice);
      const nombre = mayuscula(MESES_CORTOS[indice]);
      return (
        dibujarMes(punto, centro, altura) +
        `<text class="eje fuerte" x="${centro}" y="${BASE_MESES + RENGLONES_MESES.nombre}" text-anchor="middle">${nombre}</text>`
      );
    })
    .join("");
  return (
    `<svg width="${GRAFICO_MESES.w}" height="${GRAFICO_MESES.h}" aria-label="Resultado de cada mes vs su plan">` +
    `${patronRayado("rayado-proyeccion", colores.marcaTinta, colores.lienzo)}${columnas}` +
    dibujarVentaja(puntos, centrar) +
    `<line class="base" x1="${ANCHO_RENGLONES}" y1="${altura(0)}" x2="${GRAFICO_MESES.w}" y2="${altura(0)}"/></svg>`
  );
}

/**
 * La lectura de los meses: cómo se movió la ventaja acumulada sobre el plan.
 * @param {number[]} ventaja - acumularVentaja de enero al mes elegido.
 * @param {string} producto - producto elegido, o vacío.
 * @returns {string} el subtítulo.
 */
function leerVentaja(ventaja, producto) {
  const actual = ventaja[ventaja.length - 1];
  const mayor = Math.max(...ventaja);
  const indiceMayor = ventaja.indexOf(mayor);
  const quien = producto || "El banco";
  if (ventaja.length === 1) {
    return `Enero cerró ${formatear(Math.abs(actual))} M ${actual >= 0 ? "sobre" : "bajo"} el plan.`;
  }
  if (mayor <= 0) {
    return `${quien} va ${formatear(-actual)} M bajo el plan.`;
  }
  if (actual < 0) {
    return `${quien} pasó de ${formatear(mayor)} M de ventaja en ${MESES[indiceMayor]} a ${formatear(-actual)} M bajo el plan.`;
  }
  if (actual === mayor) {
    const crecioSiempre = ventaja.every((valor, indice) => indice === 0 || valor >= ventaja[indice - 1]);
    return crecioSiempre
      ? `La ventaja creció cada mes y llega a ${formatear(actual)} M.`
      : `La ventaja llega a ${formatear(actual)} M, la mayor del año.`;
  }
  return describirBaja(ventaja, indiceMayor);
}

/**
 * La lectura de una ventaja que bajó desde su punto más alto y sigue sobre el plan.
 * @param {number[]} ventaja - acumularVentaja de enero al mes elegido.
 * @param {number} indiceMayor - posición del mes con la mayor ventaja.
 * @returns {string} el subtítulo.
 */
function describirBaja(ventaja, indiceMayor) {
  const actual = ventaja[ventaja.length - 1];
  const menor = Math.min(...ventaja.slice(indiceMayor));
  const mesMenor = MESES[ventaja.indexOf(menor, indiceMayor)];
  const baja = `La ventaja bajó de ${formatear(ventaja[indiceMayor])} M en ${MESES[indiceMayor]} a ${formatear(menor)} en ${mesMenor}`;
  return actual === menor ? `${baja}.` : `${baja} y va en ${formatear(actual)}.`;
}

/**
 * El bloque de la utilidad o la contribución de cada mes.
 * @param {object} datos - datos.json.
 * @param {{mes: number, producto: string}} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarBloqueMeses(datos, { mes, producto }, colores) {
  const tieneProyeccion = fila(datos, "cierre", { Mes: mes }).HayForecast;
  const puntos = datos.consultas.utilidad_mensual
    .filter((punto) => punto.Producto === (producto || null))
    .sort((a, b) => a.Mes - b.Mes)
    .map((punto) => clasificarMes(punto, mes, tieneProyeccion));
  const titulo = producto ? `Contribución mensual: ${producto}` : "Utilidad neta mensual";
  const lectura = leerVentaja(acumularVentaja(puntos).slice(0, mes), producto);
  const claves = [
    ["solida", "Real"],
    ["contorno", "Plan"],
  ];
  if (tieneProyeccion) {
    claves.push(["rayada", "Proyección"]);
  }
  return (
    encabezado(ENCABEZADO_MESES, titulo, { texto: lectura, esLectura: true }, claves) +
    caja(GRAFICO_MESES, dibujarMeses(puntos, colores), "", 'data-bloque="meses"')
  );
}

// Cartera por producto

/**
 * Las 4 fotos de producto: un clic filtra la página y otro clic lo quita.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {string} el marcado.
 */
function dibujarFotos(datos, estado, fotos) {
  return fotos.fotos
    .map((foto, indice) => {
      const producto = foto.categoria;
      const esElegido = estado.producto === producto;
      const saldo = fila(datos, "cartera_producto", { Mes: estado.mes, Producto: producto }).Colocaciones;
      const zona = {
        x: FOTOS.x + (indice % FOTOS.columnas) * (FOTOS.w + FOTOS.separacionX),
        y: FOTOS.y + Math.floor(indice / FOTOS.columnas) * (FOTOS.h + FOTOS.separacionY),
        w: FOTOS.w,
        h: FOTOS.h,
      };
      const clase = esElegido ? "foto elegida" : estado.producto ? "foto atenuada" : "foto";
      return caja(
        zona,
        `<a href="${enlace(estado, { producto: esElegido ? "" : producto }, "p2")}" aria-pressed="${esElegido}">` +
          `<img src="fotos/recortes/${foto.archivo}" alt="">` +
          `<span class="pie-foto"><b><i class="casilla"></i>${escapar(producto)}</b>` +
          `<span class="num">${formatear(saldo)} M</span></span></a>`,
        clase,
        `data-producto="${escapar(producto)}"`,
      );
    })
    .join("");
}

/**
 * La barra de una medida de cartera: real sólido sobre la referencia en contorno, con el año pasado como raya.
 * @param {{real: number, referencia: number, previo: number}} largos - valores en la escala de la tabla.
 * @param {number} maximo - tope de la escala.
 * @returns {string} el SVG.
 */
function dibujarAvance({ real, referencia, previo }, maximo) {
  const { ancho, alto } = MEDIDA_AVANCE;
  const x = (valor) => (valor / maximo) * (ancho - 4) + 1;
  const xPrevio = x(previo);
  return (
    `<svg width="${ancho}" height="${alto}" aria-hidden="true">` +
    `<rect class="barra-plan" x="1" y="6" width="${x(referencia) - 1}" height="16"/>` +
    `<rect class="barra-real" x="1" y="10" width="${x(real) - 1}" height="8"/>` +
    `<line class="raya-previa" x1="${xPrevio}" y1="3" x2="${xPrevio}" y2="25"/></svg>`
  );
}

/**
 * Una tabla de cartera: una fila por producto y el banco al final; el producto elegido queda en color.
 * @param {{zona: object, bloque: string, referencia: string, unidad: string}} marco - posición, nombre, título de la
 *   referencia y unidad de las cifras.
 * @param {object[]} filas - nombre, cifra, largos y chips de cada fila.
 * @param {string} elegido - producto elegido.
 * @returns {string} el marcado.
 */
function dibujarTablaCartera({ zona, bloque, referencia, unidad }, filas, elegido) {
  const maximo = Math.max(...filas.flatMap(({ largos }) => [largos.real, largos.referencia, largos.previo]));
  const cabeza = `<div class="fila-cartera cabeza-tabla"><span class="unidad">${escapar(unidad)}</span><span class="num">Real</span><span class="num">vs ${referencia}</span><span class="num">vs año pasado</span></div>`;
  const cuerpo = filas
    .map((dato) => {
      const esBanco = dato.nombre === "Banco";
      const clases = [
        "fila-cartera",
        esBanco ? "total" : "",
        elegido && dato.nombre === elegido ? "elegida" : "",
        elegido && dato.nombre !== elegido ? "atenuada" : "",
      ];
      const deltas = dato.deltas
        .map((delta) => `<span class="num ${delta.esMejor ? "texto-bien" : "texto-falla"}">${delta.texto}</span>`)
        .join("");
      return (
        `<div class="${clases.filter(Boolean).join(" ")}"><span class="nombre-linea">${escapar(dato.nombre)}</span>` +
        `${dibujarAvance(dato.largos, maximo)}<span class="num real">${dato.cifra}</span>${deltas}</div>`
      );
    })
    .join("");
  return caja(zona, cabeza + cuerpo, "", `data-bloque="${bloque}"`);
}

/**
 * La morosidad de cada producto vs su plan y el año pasado; bajar mejora.
 * @param {object} cartera - fila de cartera_producto.
 * @returns {object} la fila de la tabla.
 */
function filaMora(cartera) {
  const deltas = [cartera.MorosidadPlan, cartera.MorosidadAnioAnterior].map((referencia) => {
    const delta = cartera.Morosidad - referencia;
    return { texto: conSigno(delta), esMejor: delta <= 0 };
  });
  return {
    nombre: cartera.Producto ?? "Banco",
    cifra: `${formatear(cartera.Morosidad)} %`,
    largos: {
      real: cartera.Morosidad,
      referencia: cartera.MorosidadPlan,
      previo: cartera.MorosidadAnioAnterior,
    },
    deltas,
  };
}

/**
 * Los desembolsos de cada producto; la barra es el avance vs su meta, así el banco cabe en la misma escala.
 * @param {object} cartera - fila de cartera_producto.
 * @returns {object} la fila de la tabla.
 */
function filaDesembolsos(cartera) {
  const { Desembolsos: real, DesembolsosMeta: meta, DesembolsosAnioAnterior: previo } = cartera;
  const deltas = [meta, previo].map((referencia) => {
    const razon = (100 * (real - referencia)) / referencia;
    return { texto: `${conSigno(razon)} %`, esMejor: razon >= 0 };
  });
  return {
    nombre: cartera.Producto ?? "Banco",
    cifra: formatear(real),
    largos: { real: real / meta, referencia: 1, previo: previo / meta },
    deltas,
  };
}

/**
 * La cartera atrasada sobre la del plan, en millones.
 * @param {object} cartera - fila de cartera_producto.
 * @returns {number} real menos plan.
 */
function excesoAtrasada(cartera) {
  return (cartera.Morosidad * cartera.Colocaciones - cartera.MorosidadPlan * cartera.ColocacionesPlan) / 100;
}

/**
 * La lectura de la morosidad: qué producto suma más atraso sobre el plan. El foco va por monto: el peor porcentaje
 * puede ser de una cartera chica. Los 4 productos están sobre su plan en los 9 meses, así que uno es parte del total.
 * @param {object[]} filas - filas de cartera_producto, con el banco al final.
 * @param {string} producto - producto elegido, o vacío.
 * @returns {string} el subtítulo.
 */
function leerMorosidad(filas, producto) {
  const banco = filas[filas.length - 1];
  const propias = filas.slice(0, -1);
  const foco = propias.find((cartera) => cartera.Producto === producto) ?? elegirMayor(propias, excesoAtrasada);
  return `${foco.Producto} suma ${formatear(excesoAtrasada(foco))} de los ${formatear(excesoAtrasada(banco))} M atrasados de más.`;
}

/**
 * La lectura de los desembolsos: cuánto falta para la meta y a qué producto le falta más.
 * @param {object} datos - datos.json.
 * @param {{mes: number, producto: string}} estado - estado de la URL.
 * @returns {string} el subtítulo.
 */
function leerDesembolsos(datos, { mes, producto }) {
  const falta = (nombre) => faltaDesembolsos(datos, mes, nombre);
  const foco = producto || elegirMayor(PRODUCTOS, falta);
  return `Faltan ${formatear(falta(null))} M para la meta, ${formatear(falta(foco))} en ${foco}.`;
}

/**
 * El bloque de cartera: fotos, morosidad, desembolsos y cobertura.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {string} el marcado.
 */
function dibujarCartera(datos, estado, fotos) {
  const { mes, producto } = estado;
  const filas = [...PRODUCTOS, null].map((nombre) => fila(datos, "cartera_producto", { Mes: mes, Producto: nombre }));
  const banco = filas[filas.length - 1];
  const deltaCobertura = banco.Cobertura - banco.CoberturaAnioAnterior;
  const guia = producto
    ? `La página muestra ${producto}. Otro clic en su foto quita el filtro.`
    : `Saldo al cierre de ${MESES[mes - 1]}. Un clic en la foto filtra la página.`;
  const armarClaves = (referencia) => [
    ["solida", "Real"],
    ["contorno", referencia],
    ["previa", "Año pasado"],
  ];
  return (
    encabezado(ENCABEZADO_PRODUCTOS, "Colocaciones por producto", { texto: guia }) +
    dibujarFotos(datos, estado, fotos) +
    encabezado(
      ENCABEZADO_MORA,
      "Morosidad por producto",
      { texto: leerMorosidad(filas, producto), esLectura: true },
      armarClaves("Plan"),
    ) +
    dibujarTablaCartera(
      { zona: TABLA_MORA, bloque: "mora", referencia: "plan", unidad: "% de colocaciones, diferencias en puntos" },
      filas.map(filaMora),
      producto,
    ) +
    encabezado(
      ENCABEZADO_DESEMBOLSOS,
      "Desembolsos por producto",
      { texto: leerDesembolsos(datos, estado), esLectura: true },
      armarClaves("Meta"),
    ) +
    dibujarTablaCartera(
      { zona: TABLA_DESEMBOLSOS, bloque: "desembolsos", referencia: "meta", unidad: "Avance vs la meta" },
      filas.map(filaDesembolsos),
      producto,
    ) +
    caja(
      COBERTURA,
      `<div><h2>Cobertura de provisiones</h2><p class="sub">Provisiones sobre cartera atrasada. No tiene meta.</p></div>` +
        `<p class="cifra num">${formatear(banco.Cobertura)}<small>%</small></p>` +
        chip(deltaCobertura, true, `${conSigno(deltaCobertura)} puntos vs año pasado`),
      "seccion cobertura",
      'data-bloque="cobertura"',
    )
  );
}

// Página

/**
 * El titular del banco: en cuántos productos la mora supera su plan y cómo va el margen bruto.
 * @param {string[]} sobrePlan - productos con más mora que su plan.
 * @param {number} brecha - margen bruto real menos plan.
 * @returns {string} el titular.
 */
function armarTitularBanco(sobrePlan, brecha) {
  const esSobre = brecha >= 0;
  const margen = `el margen bruto va ${formatear(Math.abs(brecha))} M ${esSobre ? "sobre" : "bajo"} el plan`;
  if (sobrePlan.length === 0) {
    return `La mora se mantiene en lo previsto${esSobre ? " y" : ", pero"} ${margen}`;
  }
  const nexo = esSobre ? ", pero" : " y";
  if (sobrePlan.length === 1) {
    return `${sobrePlan[0]} supera su mora prevista${nexo} ${margen}`;
  }
  const articulo = sobrePlan.length === PRODUCTOS.length ? "Los " : "";
  return `${articulo}${sobrePlan.length} productos superan su mora prevista${nexo} ${margen}`;
}

/**
 * El titular de un producto: cómo va su contribución y cómo va su mora.
 * @param {string} producto - producto elegido.
 * @param {number} brecha - contribución real menos plan.
 * @param {number} exceso - morosidad real menos plan, en puntos.
 * @returns {string} el titular.
 */
function armarTitularProducto(producto, brecha, exceso) {
  const esSobre = brecha >= 0;
  const inicio = `${producto} aporta ${formatear(Math.abs(brecha))} M ${esSobre ? "sobre" : "menos que"} su plan`;
  return exceso > 0
    ? `${inicio}${esSobre ? ", pero" : " y"} su mora lo supera en ${formatear(exceso)} puntos`
    : `${inicio}${esSobre ? " y" : ", aunque"} mantiene su mora en lo previsto`;
}

/**
 * El titular de la página, del banco o del producto elegido.
 * @param {object} datos - datos.json.
 * @param {{mes: number, producto: string}} estado - estado de la URL.
 * @returns {string} el titular.
 */
function armarTitular(datos, { mes, producto }) {
  const excesoMora = (nombre) => {
    const cartera = fila(datos, "cartera_producto", { Mes: mes, Producto: nombre });
    return cartera.Morosidad - cartera.MorosidadPlan;
  };
  if (producto) {
    return armarTitularProducto(producto, brechaLinea(datos, mes, producto, ORDEN_CONTRIBUCION), excesoMora(producto));
  }
  const sobrePlan = PRODUCTOS.filter((nombre) => excesoMora(nombre) > 0);
  return armarTitularBanco(sobrePlan, brechaLinea(datos, mes, null, ORDEN_MARGEN_BRUTO));
}

/**
 * Dibuja la página 2 para el mes y el producto elegidos.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarEstadoYCartera(datos, estado, colores, fotos) {
  const { producto } = estado;
  const lineas = armarLineas(datos, estado);
  const contenido =
    encabezado(
      ENCABEZADO_ESTADO,
      `Estado de resultados${producto ? `: ${producto}` : ""}`,
      { texto: leerEstadoResultados(datos, estado), esLectura: true },
      [
        ["suma", "Suma a la utilidad"],
        ["resta", "Resta a la utilidad"],
      ],
    ) +
    dibujarEstado(lineas) +
    dibujarBloqueMeses(datos, estado, colores) +
    dibujarCartera(datos, estado, fotos);
  return { titular: armarTitular(datos, estado), contenido };
}
