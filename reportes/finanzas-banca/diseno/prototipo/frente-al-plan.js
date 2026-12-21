// Propósito : dibuja la página 1, resultados frente al plan: el puente del plan al real de la utilidad, 3 lecturas
//             con su responsable, su acción, su desglose al reverso y su enlace a la página 2, los 5 indicadores con
//             sus razones abiertas y el cierre del año con el ritmo por mes que pide el plan.
// Entradas  : datos.json (puente, contexto_puente, resultado, cartera_producto, indicadores y cierre), el mes
//             elegido y los colores de los tokens.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  ANIO,
  MESES,
  MESES_CORTOS,
  PRODUCTOS,
  brechaLinea,
  caja,
  chip,
  chispa,
  conSigno,
  elegirMayor,
  encabezado,
  enlace,
  escapar,
  escribirNumero,
  faltaDesembolsos,
  fila,
  formatear,
  hastaMes,
  marcaEstado,
  patronRayado,
  periodo,
  pisoEje,
  serieMensual,
  variacion,
} from "./comun.js";
import { desglosarGastos, desglosarRiesgo, desglosarVolumen, dibujarReverso } from "./desgloses.js";

const ENCABEZADO_PUENTE = { x: 136, y: 128, w: 1149.4, h: 56 };
const GRAFICO_PUENTE = { x: 136, y: 196, w: 1149.4, h: 600 };
const LECTURAS = { x: 136, y: 812, w: 1149.4, h: 208 };
const ENCABEZADO_INDICADORES = { x: 1309.3, y: 128, w: 562.7, h: 56 };
const FILAS_INDICADORES = { x: 1309.3, y: 196, w: 562.7, alto: 84 };
const ENCABEZADO_CIERRE = { x: 1309.3, y: 640, w: 562.7, h: 56 };
const CIFRA_CIERRE = { x: 1309.3, y: 708, w: 562.7, h: 52 };
const BARRAS_CIERRE = { x: 1309.3, y: 772, w: 562.7, h: 118 };
const NOTA_CIERRE = { x: 1309.3, y: 900, w: 562.7, h: 24 };
const RITMO = { x: 1309.3, y: 942, w: 562.7, h: 78 };
// El puente se dibuja entre el tope y la base; arriba queda lugar para la cifra y el marcador de la lectura.
const TOPE_PUENTE = 72;
const BASE_PUENTE = 540;
const ANCHO_BARRA_PUENTE = 80;
const ALTO_MINIMO_BARRA = 2;
// Las lecturas van con letras: los números son de los marcadores de «¿Cómo leer?».
const LETRAS = ["A", "B", "C"];
const PASOS = {
  plan: "Plan",
  volumen: "Volumen",
  mix: "Mezcla de|productos",
  tasa: "Tasa",
  riesgo: "Riesgo de|crédito",
  gastos: "Gastos",
  otros: "Otros",
  real: "Real",
};
// El titular nombra la palanca que más empuja hacia el lado de la brecha.
const CAUSA_SOBRE_PLAN = {
  volumen: "un mayor volumen",
  mix: "la mezcla de productos",
  tasa: "la tasa",
  riesgo: "menores provisiones",
  gastos: "menores gastos",
  otros: "otros ingresos",
};
const CAUSA_BAJO_PLAN = {
  ...CAUSA_SOBRE_PLAN,
  volumen: "un menor volumen",
  riesgo: "mayores provisiones",
  gastos: "mayores gastos",
  otros: "otros gastos",
};
// Si la palanca que más suma sostiene toda la ventaja, el titular dice qué pasaría sin ella.
const PALANCA_AUSENTE = {
  volumen: "sin un mayor volumen",
  mix: "sin la mezcla de productos",
  tasa: "sin una mejor tasa",
  riesgo: "sin menores provisiones",
  gastos: "sin menores gastos",
  otros: "sin los otros ingresos",
};
const ORDEN_PROVISIONES = 4;
// Cada rubro del gasto operativo, por su número de orden, con lo que se dice y se hace si es el que más se pasa.
const RUBROS_GASTO = [
  { orden: 7, hallar: (monto) => `El personal costó ${monto} M de más.`, accion: "Contener las contrataciones." },
  {
    orden: 8,
    hallar: (monto) => `Los gastos generales costaron ${monto} M de más.`,
    accion: "Renegociar los contratos de servicios.",
  },
  { orden: 9, hallar: (monto) => `La depreciación costó ${monto} M de más.`, accion: "Diferir inversiones." },
];
const INDICADORES = [
  { indicador: "utilidad", nombre: "Utilidad neta acumulada", unidad: "M", esMejorSiSube: true },
  { indicador: "roe", nombre: "Rentabilidad sobre el patrimonio", unidad: "%", esMejorSiSube: true },
  { indicador: "colocaciones", nombre: "Colocaciones al cierre del mes", unidad: "M", esMejorSiSube: true },
  { indicador: "morosidad", nombre: "Morosidad", unidad: "%", esMejorSiSube: false },
  { indicador: "eficiencia", nombre: "Gasto sobre ingresos", unidad: "%", esMejorSiSube: false },
];
const MEDIDA_CHISPA = { ancho: 104, alto: 34 };
const ANCHO_ETIQUETA_CIERRE = 112;
const ANCHO_CIFRA_CIERRE = 72;
const ALTO_BARRA_CIERRE = 22;
const PASO_FILA_CIERRE = 32;
const MESES_ANIO = 12;
const MESES_RITMO = 3;
const ICONO_REVERSO = '<svg class="gira" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 15l6-6 6 6"/></svg>';

// Puente del plan al real

/**
 * Los pasos del puente del mes con el nivel en que empieza y termina cada barra.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @returns {{paso: string, valor: number, desde: number, hasta: number}[]} los 8 pasos en orden.
 */
function armarPasos(datos, mes) {
  const filas = datos.consultas.puente.filter((candidata) => candidata.Mes === mes).sort((a, b) => a.Orden - b.Orden);
  let nivel = 0;
  return filas.map(({ Paso: paso, Valor: valor }) => {
    // Plan y Real son totales: arrancan del piso. Las palancas flotan desde el nivel acumulado.
    const esTotal = paso === "plan" || paso === "real";
    const desde = esTotal ? 0 : nivel;
    nivel = esTotal ? valor : nivel + valor;
    return { paso, valor, desde, hasta: nivel };
  });
}

/**
 * Corte del eje sobre una barra total que empieza en el piso, no en cero.
 * @param {number} x - borde izquierdo de la barra.
 * @returns {string} el fondo y las dos rayas del corte.
 */
function corteEje(x) {
  const izquierda = x - 5;
  const derecha = x + ANCHO_BARRA_PUENTE + 5;
  const y = BASE_PUENTE - 16;
  return (
    `<polygon class="corte-fondo" points="${izquierda},${y + 4} ${derecha},${y - 4} ${derecha},${y + 2} ${izquierda},${y + 10}"/>` +
    `<line class="corte" x1="${izquierda}" y1="${y + 4}" x2="${derecha}" y2="${y - 4}"/>` +
    `<line class="corte" x1="${izquierda}" y1="${y + 10}" x2="${derecha}" y2="${y + 2}"/>`
  );
}

/**
 * El nombre de un paso bajo su barra, en una o dos líneas.
 * @param {string} paso - clave del paso.
 * @param {number} centro - centro de la barra.
 * @returns {string} el texto SVG.
 */
function nombrePaso(paso, centro) {
  const lineas = PASOS[paso].split("|");
  const renglones = lineas
    .map((linea, indice) => `<tspan x="${centro}" dy="${indice === 0 ? 0 : 17}">${escapar(linea)}</tspan>`)
    .join("");
  return `<text class="eje fuerte" text-anchor="middle" y="${BASE_PUENTE + 24}">${renglones}</text>`;
}

/**
 * El puente del plan al real de la utilidad acumulada, con el eje desde su piso y un marcador por lectura.
 * @param {object[]} pasos - armarPasos.
 * @param {string[]} lecturas - pasos que llevan marcador, en orden.
 * @returns {string} el SVG.
 */
function dibujarPuente(pasos, lecturas) {
  const niveles = pasos.map((paso) => paso.hasta);
  const piso = pisoEje(niveles);
  const techo = Math.max(...niveles);
  const altura = (valor) => BASE_PUENTE - ((valor - piso) / (techo - piso)) * (BASE_PUENTE - TOPE_PUENTE);
  const ranura = GRAFICO_PUENTE.w / pasos.length;
  let marcas = "";
  pasos.forEach((paso, indice) => {
    const centro = ranura * (indice + 0.5);
    const x = centro - ANCHO_BARRA_PUENTE / 2;
    const esTotal = paso.paso === "plan" || paso.paso === "real";
    const yDesde = esTotal ? BASE_PUENTE : altura(paso.desde);
    const yHasta = altura(paso.hasta);
    const arriba = Math.min(yDesde, yHasta);
    const alto = Math.max(Math.abs(yDesde - yHasta), ALTO_MINIMO_BARRA);
    const clase = esTotal ? `barra-${paso.paso}` : paso.valor >= 0 ? "barra-bien" : "barra-falla";
    marcas += `<rect class="${clase}" x="${x}" y="${arriba}" width="${ANCHO_BARRA_PUENTE}" height="${alto}"/>`;
    if (esTotal) {
      marcas += corteEje(x);
    }
    if (indice < pasos.length - 1) {
      const siguiente = ranura * (indice + 1.5) - ANCHO_BARRA_PUENTE / 2;
      marcas += `<line class="conector" x1="${x + ANCHO_BARRA_PUENTE}" y1="${yHasta}" x2="${siguiente}" y2="${yHasta}"/>`;
    }
    const cifra = esTotal ? formatear(paso.valor) : conSigno(paso.valor);
    marcas += `<text class="rotulo${esTotal ? " total" : ""}" x="${centro}" y="${arriba - 10}" text-anchor="middle">${cifra}</text>`;
    const letra = LETRAS[lecturas.indexOf(paso.paso)];
    if (letra) {
      marcas +=
        `<circle class="marca-lectura" cx="${centro}" cy="${arriba - 44}" r="12"/>` +
        `<text class="letra-lectura" x="${centro}" y="${arriba - 39.5}" text-anchor="middle">${letra}</text>`;
    }
    marcas += nombrePaso(paso.paso, centro);
  });
  return (
    `<svg width="${GRAFICO_PUENTE.w}" height="${GRAFICO_PUENTE.h}" aria-label="Puente del plan al real">` +
    `<line class="base" x1="0" y1="${BASE_PUENTE}" x2="${GRAFICO_PUENTE.w}" y2="${BASE_PUENTE}"/>${marcas}</svg>`
  );
}

// Lecturas del puente: qué explica cada palanca

/**
 * Una línea de evidencia: el real vs la referencia de un concepto.
 * @param {string} nombre - el concepto.
 * @param {{real: number, plan: number}} cifras - real y referencia.
 * @param {{unidad?: string, referencia?: string}} [formato] - cómo se escribe.
 * @returns {string} el texto.
 */
function evidencia(nombre, { real, plan }, { unidad = "", referencia = "del plan" } = {}) {
  return `${nombre}: ${formatear(real)}${unidad} vs ${formatear(plan)}${unidad} ${referencia}`;
}

/**
 * Las cifras de un concepto del puente.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {string} concepto - clave de contexto_puente.
 * @returns {{real: number, plan: number}} real y plan.
 */
function leerConcepto(datos, mes, concepto) {
  const { Ejecutado: real, Plan: plan } = fila(datos, "contexto_puente", { Mes: mes, Concepto: concepto });
  return { real, plan };
}

/**
 * Volumen: los saldos y los desembolsos vs su plan y, si resta, el producto al que más le falta. El desembolso
 * acompaña: la frase no lo presenta como la causa del saldo.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {number} valor - el paso de volumen del mes.
 * @returns {{evidencias: string[], texto: string, accion: string, foco?: string}} la lectura; sin acción si suma.
 */
function leerVolumen(datos, mes, valor) {
  const cartera = fila(datos, "cartera_producto", { Mes: mes, Producto: null });
  const evidencias = [
    evidencia("Saldo promedio", leerConcepto(datos, mes, "saldo_promedio")),
    evidencia("Saldo al cierre", leerConcepto(datos, mes, "saldo_cierre")),
    evidencia(
      "Desembolsos",
      { real: cartera.Desembolsos, plan: cartera.DesembolsosMeta },
      { referencia: "de la meta" },
    ),
  ];
  if (valor >= 0) {
    return { evidencias, texto: "El saldo promedio superó el plan.", accion: "" };
  }
  const foco = elegirMayor(PRODUCTOS, (producto) => faltaDesembolsos(datos, mes, producto));
  return {
    evidencias,
    foco,
    texto: `A ${foco} le faltaron ${formatear(faltaDesembolsos(datos, mes, foco))} M de desembolsos.`,
    accion: "Revisar su plan comercial.",
  };
}

/**
 * La frase del riesgo de crédito cuando suma a la utilidad.
 * @param {string[]} sobrePlan - productos que provisionaron más de lo planeado.
 * @returns {string} el texto.
 */
function describirRiesgoFavorable(sobrePlan) {
  if (sobrePlan.length === 0) {
    return "Los 4 productos provisionaron menos de lo planeado.";
  }
  return sobrePlan.length === 1
    ? `Solo ${sobrePlan[0]} provisionó más de lo planeado.`
    : "El banco provisionó menos de lo planeado.";
}

/**
 * Riesgo de crédito: las provisiones vs el plan y, si resta, el producto que más provisionó de más y el mejor
 * acumulado del año, que muestra cuánto se perdió. El monto es el del producto y no su parte del total, porque otro
 * producto puede compensar.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {number} valor - el paso de riesgo del mes.
 * @returns {{evidencias: string[], texto: string, accion: string, foco?: string}} la lectura; sin acción si suma.
 */
function leerRiesgo(datos, mes, valor) {
  const evidencias = [evidencia("Provisiones", leerConcepto(datos, mes, "provisiones"))];
  const exceso = (producto) => -brechaLinea(datos, mes, producto, ORDEN_PROVISIONES);
  if (valor >= 0) {
    const texto = describirRiesgoFavorable(PRODUCTOS.filter((producto) => exceso(producto) > 0));
    return { evidencias, texto, accion: "" };
  }
  const previos = serieMensual(datos, "puente", { Paso: "riesgo" }, mes - 1);
  const mejor = previos.length ? elegirMayor(previos, (punto) => punto.Valor) : null;
  if (mejor && mejor.Valor > 0) {
    evidencias.push(`Mejor acumulado del año: ${conSigno(mejor.Valor)} M en ${MESES[mejor.Mes - 1]}`);
  }
  const foco = elegirMayor(PRODUCTOS, exceso);
  return {
    evidencias,
    foco,
    texto: `${foco} provisionó ${formatear(exceso(foco))} M de más.`,
    accion: "Ajustar su admisión y cobranza.",
  };
}

/**
 * Gastos: el gasto operativo y su peso sobre los ingresos vs el plan y, si resta, el rubro que más se pasó.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {number} valor - el paso de gastos del mes.
 * @returns {{evidencias: string[], texto: string, accion: string}} la lectura; sin acción si suma.
 */
function leerGastos(datos, mes, valor) {
  const eficiencia = fila(datos, "indicadores", { Mes: mes, Indicador: "eficiencia" });
  const evidencias = [
    evidencia("Gasto operativo", leerConcepto(datos, mes, "gasto_operativo")),
    evidencia("Gasto sobre ingresos", { real: eficiencia.Ejecutado, plan: eficiencia.Plan }, { unidad: " %" }),
  ];
  if (valor >= 0) {
    return { evidencias, texto: "El gasto operativo quedó bajo el plan.", accion: "" };
  }
  const exceso = (rubro) => -brechaLinea(datos, mes, null, rubro.orden);
  const foco = elegirMayor(RUBROS_GASTO, exceso);
  return { evidencias, texto: foco.hallar(formatear(exceso(foco))), accion: foco.accion };
}

/**
 * El enlace de una lectura a la página 2, filtrada por el producto que explica la palanca. Va fuera de la tarjeta que
 * gira: en Power BI es un botón nativo, y sobre él el mouse deja de estar en la tarjeta.
 * @param {object} estado - estado de la URL.
 * @param {string} [foco] - el producto; sin él, la página 2 abre con el banco.
 * @returns {string} el enlace.
 */
function enlazarDetalle(estado, foco = "") {
  const texto = foco ? `Ver el detalle de ${foco}` : "Ver el estado de resultados";
  return `<a class="enlace-lectura" href="${enlace(estado, { producto: foco }, "p2")}">${escapar(texto)}</a>`;
}

/**
 * Las 3 lecturas bajo el puente, cada una con su letra, su desglose al reverso y su enlace a la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object[]} pasos - armarPasos.
 * @returns {{claves: string[], marcado: string}} los pasos con marcador y el marcado de la franja.
 */
function armarLecturas(datos, estado, pasos) {
  const { mes } = estado;
  const valor = (clave) => pasos.find((paso) => paso.paso === clave).valor;
  const lecturas = [
    { clave: "volumen", ...leerVolumen(datos, mes, valor("volumen")), desglose: desglosarVolumen(datos, mes) },
    {
      clave: "riesgo",
      ...leerRiesgo(datos, mes, valor("riesgo")),
      desglose: desglosarRiesgo(datos, mes),
    },
    { clave: "gastos", ...leerGastos(datos, mes, valor("gastos")), desglose: desglosarGastos(datos, mes) },
  ];
  const columnas = lecturas
    .map((lectura, indice) => {
      const cifra = valor(lectura.clave);
      return (
        `<div class="lectura"><div class="tarjeta" tabindex="0"><div class="cabeza-lectura"><span class="marcador-lectura">${LETRAS[indice]}</span>` +
        `<b>${escapar(PASOS[lectura.clave].replace("|", " "))}</b>` +
        `<span class="num fuerte ${cifra >= 0 ? "texto-bien" : "texto-falla"}">${conSigno(cifra)} M</span>${ICONO_REVERSO}</div>` +
        `<div class="evidencias">${lectura.evidencias.map((linea) => `<p class="evidencia num">${escapar(linea)}</p>`).join("")}</div>` +
        `<p class="texto-lectura" data-prosa>${escapar(lectura.texto)}</p>` +
        (lectura.accion ? `<p class="accion-lectura" data-prosa>${escapar(lectura.accion)}</p>` : "") +
        `${dibujarReverso(lectura.desglose)}</div>${enlazarDetalle(estado, lectura.foco)}</div>`
      );
    })
    .join("");
  return {
    claves: lecturas.map((lectura) => lectura.clave),
    marcado: caja(LECTURAS, columnas, `lecturas${estado.caras ? " giradas" : ""}`),
  };
}

// Indicadores

/**
 * Las 2 partes de una razón vs el plan: dicen cuál de las dos la movió.
 * @param {string} indicador - clave del indicador.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @returns {string} la línea, o vacío si el indicador no es una razón.
 */
function abrirRazon(indicador, datos, mes) {
  const leer = (nombre) => fila(datos, "indicadores", { Mes: mes, Indicador: nombre });
  const variar = ({ Ejecutado: real, Plan: plan }) => variacion(real, plan);
  if (indicador === "roe") {
    const utilidad = leer("utilidad");
    const roe = leer("roe");
    // El patrimonio promedio es utilidad anualizada entre rentabilidad: el factor del año se cancela en la variación.
    const promedio = variacion(utilidad.Ejecutado / roe.Ejecutado, utilidad.Plan / roe.Plan);
    return `Utilidad ${variar(utilidad)}, patrimonio promedio ${promedio} vs plan`;
  }
  if (indicador === "morosidad") {
    const atrasada = variar(leer("cartera_atrasada"));
    return `Cartera atrasada ${atrasada}, colocaciones ${variar(leer("colocaciones"))} vs plan`;
  }
  if (indicador === "eficiencia") {
    const [gasto, ingreso] = ["gasto_operativo", "ingreso_operativo"].map((concepto) =>
      variar(fila(datos, "contexto_puente", { Mes: mes, Concepto: concepto })),
    );
    return `Gasto ${gasto}, ingresos ${ingreso} vs plan`;
  }
  return "";
}

/**
 * Una fila de indicador: cifra, minigráfica de enero al mes, chips vs el plan y el año pasado y, si es una razón,
 * sus 2 partes debajo.
 * @param {object} definicion - elemento de INDICADORES.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {number} indice - posición de la fila.
 * @returns {string} el marcado de la fila.
 */
function filaIndicador(definicion, datos, mes, indice) {
  const serie = serieMensual(datos, "indicadores", { Indicador: definicion.indicador }, mes);
  const actual = serie[serie.length - 1];
  const esRazon = definicion.unidad === "%";
  const sufijo = esRazon ? " puntos" : ` ${definicion.unidad}`;
  const chips = [
    ["Plan", "vs plan"],
    ["AnioAnterior", "vs año pasado"],
  ]
    .filter(([columna]) => actual[columna] !== null)
    .map(([columna, texto]) => {
      const delta = actual.Ejecutado - actual[columna];
      return chip(delta, definicion.esMejorSiSube, `${conSigno(delta)}${sufijo} ${texto}`);
    })
    .join("");
  const razon = abrirRazon(definicion.indicador, datos, mes);
  const zona = {
    x: FILAS_INDICADORES.x,
    y: FILAS_INDICADORES.y + indice * FILAS_INDICADORES.alto,
    w: FILAS_INDICADORES.w,
    h: FILAS_INDICADORES.alto,
  };
  return caja(
    zona,
    `<div><p class="nombre-indicador">${escapar(definicion.nombre)}</p>` +
      `<p class="cifra num">${formatear(actual.Ejecutado)}<small>${definicion.unidad}</small></p></div>` +
      chispa(
        serie.map((punto) => punto.Ejecutado),
        serie.map((punto) => punto.Plan),
        MEDIDA_CHISPA,
      ) +
      `<div class="chips">${chips}</div>` +
      (razon ? `<p class="razon-abierta num">${escapar(razon)}</p>` : ""),
    `fila-indicador${razon ? " con-razon" : ""}`,
    `data-indicador="${definicion.indicador}"`,
  );
}

// Cierre del año

/**
 * Las barras del cierre: año pasado, plan del año y proyección, con lo que aportan otros ingresos del resto del
 * año rayado y el plan como línea punteada.
 * @param {object} cierre - la fila de cierre del mes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG.
 */
function dibujarBarrasCierre(cierre, colores) {
  const valores = [cierre.AnioAnterior, cierre.PlanAnual, cierre.CierreProyectado, cierre.CierreSinOtrosResto];
  const piso = pisoEje(valores);
  const techo = Math.max(...valores);
  const ancho = BARRAS_CIERRE.w - ANCHO_ETIQUETA_CIERRE - ANCHO_CIFRA_CIERRE;
  const x = (valor) => ANCHO_ETIQUETA_CIERRE + ((valor - piso) / (techo - piso)) * ancho;
  const filas = [
    { nombre: "Año pasado", valor: cierre.AnioAnterior, clase: "barra-contexto" },
    { nombre: "Plan del año", valor: cierre.PlanAnual, clase: "barra-plan" },
    { nombre: "Proyección", valor: cierre.CierreSinOtrosResto, clase: "barra-real" },
  ];
  let marcas = patronRayado("rayado-otros", colores.marcaTinta, colores.lienzo);
  filas.forEach((barra, indice) => {
    const y = indice * PASO_FILA_CIERRE;
    marcas +=
      `<text class="eje fuerte" x="0" y="${y + 16}">${barra.nombre}</text>` +
      `<rect class="${barra.clase}" x="${ANCHO_ETIQUETA_CIERRE}" y="${y}" width="${x(barra.valor) - ANCHO_ETIQUETA_CIERRE}" height="${ALTO_BARRA_CIERRE}"/>`;
  });
  const yProyeccion = 2 * PASO_FILA_CIERRE;
  const inicioOtros = Math.min(cierre.CierreSinOtrosResto, cierre.CierreProyectado);
  const finOtros = Math.max(cierre.CierreSinOtrosResto, cierre.CierreProyectado);
  marcas += `<rect class="barra-otros" fill="url(#rayado-otros)" x="${x(inicioOtros)}" y="${yProyeccion}" width="${x(finOtros) - x(inicioOtros)}" height="${ALTO_BARRA_CIERRE}"/>`;
  for (const [indice, valor] of [cierre.AnioAnterior, cierre.PlanAnual, cierre.CierreProyectado].entries()) {
    const fin = indice === 2 ? x(finOtros) : x(valor);
    marcas += `<text class="rotulo${indice === 2 ? " total" : ""}" x="${fin + 8}" y="${indice * PASO_FILA_CIERRE + 16}">${formatear(valor)}</text>`;
  }
  const xPlan = x(cierre.PlanAnual);
  marcas +=
    `<line class="linea-plan" x1="${xPlan}" y1="-6" x2="${xPlan}" y2="${yProyeccion + ALTO_BARRA_CIERRE + 6}"/>` +
    `<rect fill="url(#rayado-otros)" x="0" y="${yProyeccion + 36}" width="16" height="12"/>` +
    `<text class="eje" x="24" y="${yProyeccion + 46}">Otros ingresos del resto del año. El eje empieza en ${escribirNumero(piso, 0)}.</text>`;
  return `<svg width="${BARRAS_CIERRE.w}" height="${BARRAS_CIERRE.h}" aria-label="Cierre del año">${marcas}</svg>`;
}

/**
 * El ritmo que pide el plan: la utilidad por mes de los últimos 3 meses, la que hace falta en los que quedan para
 * cumplir el plan del año y la que prevé el banco.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {object} cierre - la fila de cierre del mes.
 * @returns {string} el marcado.
 */
function dibujarRitmo(datos, mes, cierre) {
  const serie = serieMensual(datos, "utilidad_mensual", { Producto: null }, mes);
  const recientes = serie.slice(-MESES_RITMO);
  const avance = serie[serie.length - 1].EjecutadoAcumulado;
  const quedan = MESES_ANIO - mes;
  const ritmo = recientes.reduce((suma, punto) => suma + punto.Ejecutado, 0) / recientes.length;
  const necesario = (cierre.PlanAnual - avance) / quedan;
  const prevista = (cierre.CierreProyectado - avance) / quedan;
  const alcanza = ritmo >= necesario;
  const tramo = mes === 1 ? MESES[0] : `${MESES_CORTOS[recientes[0].Mes - 1]} a ${MESES_CORTOS[mes - 1]}`;
  const cifras = [
    [ritmo, `Real de ${tramo}`, alcanza ? "bien" : "falla"],
    [necesario, "Requerida para el plan", ""],
    [prevista, `${cierre.HayForecast ? "Proyección" : "Plan"} de ${MESES_CORTOS[mes]} a dic.`, ""],
  ];
  const celdas = cifras
    .map(
      ([valor, rotulo, estado]) =>
        `<div><p class="cifra-ritmo num${estado ? ` texto-${estado}` : ""}">${estado ? marcaEstado(estado) : ""}` +
        `${formatear(valor)}<small>M</small></p><p class="rotulo-ritmo">${escapar(rotulo)}</p></div>`,
    )
    .join("");
  return caja(
    RITMO,
    `<p class="titulo-ritmo">Utilidad mensual promedio</p><div class="celdas-ritmo">${celdas}</div>`,
    "ritmo",
    `data-estado="${alcanza ? "alcanza" : "no alcanza"}"`,
  );
}

/**
 * El cierre del año: cifra proyectada, chips, barras, qué tan dependiente es de otros ingresos y el ritmo por mes.
 * @param {object} datos - datos.json.
 * @param {number} mes - mes elegido.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del bloque.
 */
function dibujarCierre(datos, mes, colores) {
  const cierre = fila(datos, "cierre", { Mes: mes });
  const inicio = mes === 1 ? "de enero" : hastaMes(mes);
  const aporte = cierre.HayForecast ? "la proyección del banco" : "el plan";
  const origen = `Suma el real ${inicio} y ${aporte} de ${MESES_CORTOS[mes]} a dic.`;
  const brechaSinOtros = cierre.CierreSinOtrosResto - cierre.PlanAnual;
  const nota =
    brechaSinOtros < 0
      ? `Sin ellos, cerraría ${formatear(-brechaSinOtros)} M bajo el plan.`
      : "Aun sin ellos, cerraría sobre el plan.";
  const chips =
    chip(
      cierre.CierreProyectado - cierre.PlanAnual,
      true,
      `${conSigno(cierre.CierreProyectado - cierre.PlanAnual)} M vs plan del año`,
    ) +
    chip(
      cierre.CierreProyectado - cierre.AnioAnterior,
      true,
      `${conSigno(cierre.CierreProyectado - cierre.AnioAnterior)} M vs año pasado`,
    );
  return (
    encabezado(ENCABEZADO_CIERRE, `Proyección de cierre ${ANIO}`, { texto: origen }) +
    caja(
      CIFRA_CIERRE,
      `<p class="cifra num">${formatear(cierre.CierreProyectado)}<small>M</small></p><div class="chips en-fila">${chips}</div>`,
      "cifra-cierre",
    ) +
    caja(BARRAS_CIERRE, dibujarBarrasCierre(cierre, colores)) +
    caja(NOTA_CIERRE, `<p class="nota" data-prosa>${escapar(nota)}</p>`) +
    dibujarRitmo(datos, mes, cierre)
  );
}

// Página

/**
 * El titular de hallazgo: cuánto se separa la utilidad del plan y qué palanca lo explica o, si una sola la
 * sostiene, qué pasaría sin ella.
 * @param {object[]} pasos - armarPasos.
 * @param {number} mes - mes elegido.
 * @returns {string} el titular.
 */
function armarTitular(pasos, mes) {
  const plan = pasos[0].valor;
  const real = pasos[pasos.length - 1].valor;
  const palancas = pasos.slice(1, -1);
  if (real >= plan) {
    const mayor = elegirMayor(palancas, (palanca) => palanca.valor);
    const sinMayor = real - plan - mayor.valor;
    if (sinMayor < 0) {
      return `El banco ganó ${formatear(real - plan)} M más de lo planeado, pero ${PALANCA_AUSENTE[mayor.paso]} iría ${formatear(-sinMayor)} M por debajo`;
    }
    return `El banco ganó ${formatear(real - plan)} M más de lo planeado ${hastaMes(mes)}, sobre todo por ${CAUSA_SOBRE_PLAN[mayor.paso]}`;
  }
  const menor = elegirMayor(palancas, (palanca) => -palanca.valor);
  return `El banco ganó ${formatear(plan - real)} M menos de lo planeado ${hastaMes(mes)}, sobre todo por ${CAUSA_BAJO_PLAN[menor.paso]}`;
}

/**
 * Dibuja la página 1 para el mes elegido. El producto no la filtra: es la vista del banco.
 * @param {object} datos - datos.json.
 * @param {{mes: number, caras: boolean}} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarFrenteAlPlan(datos, estado, colores) {
  const { mes } = estado;
  const pasos = armarPasos(datos, mes);
  const lecturas = armarLecturas(datos, estado, pasos);
  const piso = pisoEje(pasos.map((paso) => paso.hasta));
  const contenido =
    encabezado(ENCABEZADO_PUENTE, "Variación de utilidad neta vs plan", {
      texto: `El eje empieza en ${escribirNumero(piso, 0)} para que se vea cada palanca, por eso Plan y Real van cortados.`,
    }) +
    caja(GRAFICO_PUENTE, dibujarPuente(pasos, lecturas.claves), "", 'data-bloque="puente"') +
    lecturas.marcado +
    encabezado(
      ENCABEZADO_INDICADORES,
      "Indicadores clave",
      { texto: mes === 1 ? "Cifras de enero" : `Evolución de ${periodo(mes)}` },
      [
        ["linea-real", "Real"],
        ["linea-punteada", "Plan"],
      ],
    ) +
    INDICADORES.map((definicion, indice) => filaIndicador(definicion, datos, mes, indice)).join("") +
    dibujarCierre(datos, mes, colores);
  return { titular: armarTitular(pasos, mes), contenido };
}
