// Propósito : dibuja la página 1, metas de la semana: cuatro tarjetas con minigráfica (semana, mes a la fecha,
//             solicitudes y aprobación), la fila de fotos de producto que filtra la página, la brecha por zona (o
//             por agencia de la zona elegida) con las llamadas del lunes, y el avance de las solicitudes.
// Entradas  : datos.json (semanas, prorrateo, avance, agencias y solicitudes) y el estado de la URL.
// Salidas   : el titular, el contexto y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  FECHA_CORTE,
  PRODUCTOS,
  ZONAS,
  avisoMadurez,
  caja,
  celda,
  chipVarianza,
  chispa,
  conSigno,
  enlace,
  entero,
  esCero,
  escapar,
  estaBajoMeta,
  fechaCompleta,
  fechaCorta,
  formatear,
  leerSemana,
  madurez,
  porcentaje,
  semanasHasta,
} from "./comun.js";
import { armarLlamadas, leerSemanaMetas } from "./lecturas.js";

const COLUMNAS = [272, 681, 1090, 1499];
const ANCHO_COLUMNA = 397;
const FILA_TARJETAS = { y: 120, h: 172 };
const CABEZA_PRODUCTOS = { x: 272, y: 306, w: 1624, h: 28 };
const FILA_FOTOS = { y: 342, h: 234 };
const PANEL_ZONAS = { x: 272, y: 592, w: 806, h: 440 };
const PANEL_SOLICITUDES = { x: 1090, y: 592, w: 806, h: 440 };
const CHISPA = { ancho: 140, alto: 44 };
const ANCHO_BARRAS_ZONA = 430;
// Espacio a cada lado de las barras para su cifra.
const MARGEN_CIFRA_BARRA = 56;
const SIN_COMPARACION = "Sin comparación: 2024 no está en el reporte";
const VS_ANIO_PASADO = "vs año pasado";
// Alto del panel para las filas y las llamadas, descontados su título, su subtítulo y el encabezado.
const ALTO_UTIL_RANKING = 330;
const ALTO_MAXIMO_FILA = 40;
const ALTO_CABEZA_LLAMADAS = 38;
const ALTO_LLAMADA = 42;
const MAXIMO_AGENCIAS = 8;
const ANCHO_BARRAS_SOLICITUD = 440;

// Tarjetas

/**
 * Las cifras de las semanas de la minigráfica.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{avance: object[], solicitudes: object[]}} una fila por semana, de la más antigua a la elegida.
 */
function serieTarjetas(datos, estado, semana) {
  const semanas = semanasHasta(datos, semana);
  return {
    avance: semanas.map((otra) => celda(datos, "avance", otra.Clave, estado.zona, estado.producto)),
    solicitudes: semanas.map((otra) => celda(datos, "solicitudes", otra.Clave, estado.zona, estado.producto)),
    semanas,
  };
}

/**
 * Columnas de las semanas del mes: real y meta, con la elegida en color.
 * @param {object[]} semanas - semanas del mes hasta la elegida.
 * @param {object[]} filas - su avance.
 * @param {boolean} conMeta - si el año tiene meta.
 * @returns {string} el SVG.
 */
function columnasMes(semanas, filas, conMeta) {
  const maximo = Math.max(...filas.map((fila) => Math.max(fila.Monto, fila.MetaCorte ?? 0))) * 1.08;
  // Un mes tiene 4 o 5 semanas: el paso se reparte para que la quinta no salga de la tarjeta.
  const paso = CHISPA.ancho / Math.max(4, filas.length);
  const ancho = Math.min(24, paso - 6);
  const marcas = filas
    .map((fila, indice) => {
      const x = 6 + indice * paso;
      const alto = (fila.Monto / maximo) * CHISPA.alto;
      const clase = indice === filas.length - 1 ? "foco" : "contexto";
      const altoMeta = CHISPA.alto - (fila.MetaCorte / maximo) * CHISPA.alto;
      const meta = conMeta
        ? `<line class="guia" x1="${x - 3}" x2="${x + ancho + 3}" y1="${altoMeta}" y2="${altoMeta}"/>`
        : "";
      return `<rect class="${clase}" x="${x}" y="${CHISPA.alto - alto}" width="${ancho}" height="${alto}" rx="3"/>${meta}`;
    })
    .join("");
  const titulo = semanas.map((semana) => fechaCorta(semana.Inicio)).join(", ");
  return `<svg class="chispa columnas" width="${CHISPA.ancho + 8}" height="${CHISPA.alto + 4}" aria-hidden="true"><title>${titulo}</title>${marcas}</svg>`;
}

/**
 * Comparación con el mismo período del año pasado, o por qué no la hay.
 * @param {object} semana - la semana elegida.
 * @param {number} delta - la variación; positiva es mejor.
 * @param {string} resto - la unidad y la comparación.
 * @returns {string} el chip o la nota.
 */
function comparacion(semana, delta, resto) {
  return semana.ConPy ? chipVarianza(delta, resto) : `<span class="etq">${SIN_COMPARACION}</span>`;
}

/**
 * El contenido de una tarjeta con cifra.
 * @param {{etiqueta: string, leyenda: string, cifra: string, grafico: string, linea: string, detalle: string,
 *   atenuada?: boolean}} partes - lo que lleva.
 * @returns {string} el marcado.
 */
function tarjeta(partes) {
  return (
    `<div class="cabeza-tarjeta"><span class="etq">${escapar(partes.etiqueta)}</span><span class="ley">${escapar(partes.leyenda)}</span></div>` +
    `<div class="cuerpo-tarjeta"><p class="cifra num${partes.atenuada ? " atenuado" : ""}">${partes.cifra}</p>${partes.grafico}</div>` +
    `<p class="linea-tarjeta num">${partes.linea}</p><p class="etq num detalle">${partes.detalle}</p>`
  );
}

/**
 * Las líneas de avance de las dos tarjetas de desembolso: la semana y el mes a la fecha.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - su fila de avance.
 * @returns {{semana: string, mes: string}} el marcado de cada línea.
 */
function lineasDesembolso(semana, avance) {
  const sinMeta = '<span class="etq">2025 no tiene meta</span>';
  // Sin meta ni año previo, una sola nota: las dos juntas no entran en la tarjeta.
  if (!semana.ConMeta && !semana.ConPy) {
    return { semana: '<span class="etq">2025 no tiene meta ni año previo para comparar</span>', mes: sinMeta };
  }
  const variacion = comparacion(semana, avance.VariacionPyPct, `% ${VS_ANIO_PASADO}`);
  if (!semana.ConMeta) {
    return { semana: sinMeta + variacion, mes: sinMeta };
  }
  return {
    semana: `<span><b>${porcentaje(avance.AvancePct)}</b> de la meta: ${formatear(avance.MetaCorte)}</span>${variacion}`,
    mes: `<span><b>${porcentaje(avance.AvanceMesPct)}</b> de la meta a la fecha: ${formatear(avance.MetaMes)}</span>`,
  };
}

/**
 * De qué se compone la variación de la semana: cuántas operaciones y de qué monto promedio.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - su fila de avance.
 * @returns {string} las dos variaciones o, sin año previo, las dos cifras.
 */
function detalleSemana(semana, avance) {
  const promedio = (1000 * avance.Monto) / avance.Operaciones;
  if (!semana.ConPy) {
    return `${entero(avance.Operaciones)} operaciones, monto promedio ${formatear(promedio)} K`;
  }
  const promedioPy = (1000 * avance.MontoPy) / avance.OperacionesPy;
  const variar = (actual, previo) => `${conSigno(100 * (actual / previo - 1))} %`;
  return (
    `Operaciones ${variar(avance.Operaciones, avance.OperacionesPy)} y ` +
    `monto promedio ${variar(promedio, promedioPy)}`
  );
}

/**
 * La línea de la tarjeta de aprobación: el cambio contra el año pasado, o por qué no se compara.
 * @param {object} semana - la semana elegida.
 * @param {object} solicitud - su fila de solicitudes.
 * @returns {string} el marcado de la línea.
 */
function lineaAprobacion(semana, solicitud) {
  const { decididaPct, esMadura } = madurez(solicitud);
  if (!esMadura) {
    return avisoMadurez(decididaPct);
  }
  if (!semana.ConPy) {
    return `<span class="etq">${SIN_COMPARACION}</span>`;
  }
  const previo = solicitud.AprobacionPyPct;
  return chipVarianza(solicitud.AprobacionPct - previo, `puntos ${VS_ANIO_PASADO}: ${porcentaje(previo)}`);
}

/**
 * Las cuatro tarjetas de la fila de arriba.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {{semana: object, avance: object, solicitud: object}} contexto - la semana y sus filas.
 * @returns {string} el marcado de las tarjetas.
 */
function dibujarTarjetas(datos, estado, { semana, avance, solicitud }) {
  const serie = serieTarjetas(datos, estado, semana);
  const delMes = serie.semanas
    .map((otra, indice) => ({ otra, fila: serie.avance[indice] }))
    .filter(({ otra }) => otra.Mes === semana.Mes);
  const lineas = lineasDesembolso(semana, avance);
  const { decididaPct, esMadura } = madurez(solicitud);
  const tasa = solicitud.AprobacionPct;
  const contenidos = [
    tarjeta({
      etiqueta: "Desembolsos de la semana",
      leyenda: semana.ConMeta ? "real y meta" : "por semana",
      cifra: `${formatear(avance.Monto)}<small>M</small>`,
      grafico: chispa(
        serie.avance.map((fila) => fila.Monto),
        semana.ConMeta ? serie.avance.map((fila) => fila.MetaCorte) : [],
        CHISPA,
      ),
      linea: lineas.semana,
      detalle: detalleSemana(semana, avance),
    }),
    tarjeta({
      etiqueta: "Desembolsos del mes a la fecha",
      leyenda: "semanas del mes",
      cifra: `${formatear(avance.MontoMes)}<small>M</small>`,
      grafico: columnasMes(
        delMes.map(({ otra }) => otra),
        delMes.map(({ fila }) => fila),
        semana.ConMeta,
      ),
      linea: lineas.mes,
      detalle: `${entero(avance.OperacionesMes)} operaciones al ${fechaCorta(semana.FinMes)}`,
    }),
    tarjeta({
      etiqueta: "Solicitudes recibidas",
      leyenda: "por semana",
      cifra: entero(solicitud.Ingresadas),
      grafico: chispa(
        serie.solicitudes.map((fila) => fila.Ingresadas),
        [],
        CHISPA,
      ),
      linea: comparacion(
        semana,
        solicitud.VariacionIngresadasPyPct,
        `% ${VS_ANIO_PASADO}: ${entero(solicitud.IngresadasPy ?? 0)}`,
      ),
      detalle: `${porcentaje(decididaPct)} ya tiene respuesta: ${entero(solicitud.Decididas)}`,
    }),
    tarjeta({
      etiqueta: "Tasa de aprobación",
      leyenda: "por semana",
      cifra: tasa === null ? "Sin respuestas" : `${formatear(tasa)}<small>%</small>`,
      grafico: chispa(
        serie.solicitudes.map((fila) => fila.AprobacionPct ?? 0),
        [],
        CHISPA,
      ),
      linea: lineaAprobacion(semana, solicitud),
      detalle: `${entero(solicitud.Aprobadas)} de ${entero(solicitud.Decididas)} con respuesta`,
      atenuada: !esMadura,
    }),
  ];
  return contenidos
    .map((contenido, indice) =>
      caja(
        { x: COLUMNAS[indice], y: FILA_TARJETAS.y, w: ANCHO_COLUMNA, h: FILA_TARJETAS.h },
        contenido,
        "superficie tarjeta",
        `data-bloque="tarjeta-${indice + 1}"`,
      ),
    )
    .join("");
}

// Fotos de producto

/**
 * Lo que dice una tarjeta de producto de su meta y del año pasado, o por qué no puede decirlo.
 * @param {object} semana - la semana elegida.
 * @param {object} fila - la fila de avance del producto.
 * @returns {{avance: string, variacion: string}} el texto del avance y el marcado de la variación.
 */
function compararFoto(semana, fila) {
  return {
    avance: semana.ConMeta ? `${porcentaje(fila.AvancePct)} de su meta` : "2025 no tiene meta",
    variacion: semana.ConPy
      ? `<span class="etq">${VS_ANIO_PASADO}</span>${chipVarianza(fila.VariacionPyPct, "%")}`
      : '<span class="etq">2024 no está en el reporte</span>',
  };
}

/**
 * La fila de fotos de producto: cada una filtra la página y otro clic lo quita.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {string[]} foco - los nombres que van en color.
 * @returns {string} el encabezado y las 4 tarjetas.
 */
function dibujarFotos(datos, estado, semana, foco) {
  const filas = PRODUCTOS.map((producto) => celda(datos, "avance", semana.Clave, estado.zona, producto));
  const techo = semana.ConMeta
    ? Math.max(110, ...filas.map((fila) => fila.AvancePct + 4))
    : Math.max(...filas.map((fila) => fila.Monto)) * 1.05;
  const cabeza = caja(
    CABEZA_PRODUCTOS,
    `<h2>Desembolsos por producto${estado.zona ? `: ${escapar(estado.zona)}` : ""}</h2>` +
      '<span class="etq">Clic en una foto para filtrar la página</span>',
    "cabeza-seccion",
  );
  const tarjetas = PRODUCTOS.map((producto, indice) => {
    const fila = filas[indice];
    const esElegida = estado.producto === producto;
    const atenuada = estado.producto && !esElegida ? " atenuada" : "";
    const largo = semana.ConMeta ? fila.AvancePct : fila.Monto;
    const meta = semana.ConMeta ? `<span class="meta" style="left:${(100 / techo) * 100}%"></span>` : "";
    const { avance, variacion } = compararFoto(semana, fila);
    const href = enlace(estado, { producto: esElegida ? "" : producto }, "p1");
    const contenido =
      `<a class="tarjeta-foto" href="${href}" aria-pressed="${esElegida}">` +
      `<img src="fotos/recortes/${producto.toLowerCase()}.jpg" alt="">` +
      `<span class="cuerpo"><span class="nombre">${producto}<span class="casilla"></span></span>` +
      `<span class="valor"><span class="cifra-media num">${formatear(fila.Monto)}<small>M</small></span><span class="etq num">${avance}</span></span>` +
      `<span class="pista"><span class="barra" style="width:${Math.min(100, (largo / techo) * 100)}%"></span>${meta}</span>` +
      `<span class="pie-foto">${variacion}</span></span></a>`;
    return caja(
      { x: COLUMNAS[indice], y: FILA_FOTOS.y, w: ANCHO_COLUMNA, h: FILA_FOTOS.h },
      contenido,
      `superficie categoria${esElegida ? " elegida" : ""}${foco.includes(producto) ? " en-foco" : ""}${atenuada}`,
      indice === 0 ? 'data-bloque="fotos"' : "",
    );
  }).join("");
  return cabeza + tarjetas;
}

// Brecha por zona o por agencia

/**
 * Una fila de la brecha: lo que dibuja la barra y sus dos avances.
 * @param {string} nombre - la zona, la agencia o el total.
 * @param {number} brecha - real menos meta, en millones; negativa si faltó.
 * @param {number[]} avances - los dos porcentajes de avance, en el orden de las columnas.
 * @returns {{nombre: string, barra: number, rotulo: string, cifras: string[]}} la fila.
 */
function filaBrecha(nombre, brecha, avances) {
  return { nombre, barra: brecha, rotulo: conSigno(brecha), cifras: avances.map(porcentaje) };
}

/**
 * Una fila de un año sin meta: el monto de la semana.
 * @param {string} nombre - la zona, la agencia o el total.
 * @param {number} monto - lo desembolsado, en millones.
 * @returns {{nombre: string, barra: number, rotulo: string, cifras: string[]}} la fila, sin avances.
 */
function filaMonto(nombre, monto) {
  return { nombre, barra: monto, rotulo: formatear(monto), cifras: [] };
}

/**
 * Las zonas de la semana, de la que más le falta a la que más pasa su meta; sin meta, de mayor a menor monto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {string[]} foco - las zonas que nombra el titular.
 * @returns {object} título, subtítulo, columnas, fila de referencia y filas.
 */
function leerZonas(datos, estado, semana, foco) {
  const aFila = (avance, nombre) =>
    semana.ConMeta
      ? filaBrecha(nombre, avance.Monto - avance.MetaCorte, [avance.AvancePct, avance.AvanceMesPct])
      : filaMonto(nombre, avance.Monto);
  const avances = ZONAS.map((zona) => ({
    zona,
    avance: celda(datos, "avance", semana.Clave, zona, estado.producto),
  }));
  const filas = avances
    .map(({ zona, avance }) => ({ ...aFila(avance, zona), tipo: foco.includes(zona) ? "foco" : "" }))
    .sort((a, b) => (semana.ConMeta ? a.barra - b.barra : b.barra - a.barra));
  const atras = avances.filter(({ avance }) => semana.ConMeta && estaBajoMeta(avance)).length;
  return {
    titulo: semana.ConMeta ? "Brecha vs meta por zona" : "Desembolsos por zona",
    sub: semana.ConMeta ? contarAtrasados(atras, ZONAS.length, "zonas", "su meta") : "2025 no tiene meta",
    columnas: semana.ConMeta ? ["Semana", "Mes"] : [],
    referencia: aFila(celda(datos, "avance", semana.Clave, "", estado.producto), "Toda la red"),
    filas,
    resto: "",
  };
}

/**
 * Cuántas zonas o agencias quedaron bajo su meta.
 * @param {number} atras - cuántas.
 * @param {number} total - de cuántas.
 * @param {string} grupo - zonas o agencias.
 * @param {string} meta - de qué meta se habla.
 * @returns {string} el subtítulo.
 */
function contarAtrasados(atras, total, grupo, meta) {
  return atras ? `${atras} de ${total} ${grupo} bajo ${meta}` : `Ninguna de las ${total} ${grupo} bajo ${meta}`;
}

/**
 * Las agencias de la zona elegida por los millones que les faltan en el mes a la fecha: una sola operación grande
 * mueve la semana de una agencia, y el mes no. Sin meta, por el monto de la semana. No baja a producto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {object} título, subtítulo, columnas, fila de referencia, filas a la vista y resumen de las demás.
 */
function leerAgencias(datos, estado, semana) {
  const { ConMeta: conMeta } = semana;
  const aFila = (fila, nombre) =>
    conMeta
      ? filaBrecha(nombre, fila.MontoMes - fila.MetaMes, [fila.AvanceMesPct, fila.AvanceSemanaPct])
      : filaMonto(nombre, fila.Monto);
  const agencias = datos.consultas.agencias.filter(
    (agencia) => agencia.Clave === semana.Clave && agencia.Zona === estado.zona,
  );
  const filas = agencias
    .map((agencia) => ({
      ...aFila(agencia, agencia.CodigoAgencia),
      tipo: agencia.CodigoAgencia === estado.agencia ? "elegida" : "",
    }))
    .sort((a, b) => (conMeta ? a.barra - b.barra : b.barra - a.barra));
  // Las que más faltan son las que se llaman: el resto se resume en una línea, y la elegida siempre se ve.
  const elegida = filas.findIndex((fila) => fila.tipo);
  const visibles = filas.slice(0, MAXIMO_AGENCIAS);
  if (elegida >= MAXIMO_AGENCIAS) {
    visibles[MAXIMO_AGENCIAS - 1] = filas[elegida];
  }
  const ocultas = filas.filter((fila) => !visibles.includes(fila));
  const total = celda(datos, "avance", semana.Clave, estado.zona, "");
  const atras = agencias.filter((agencia) => conMeta && estaBajoMeta({ AvancePct: agencia.AvanceMesPct })).length;
  return {
    titulo: conMeta ? `Brecha del mes por agencia: ${estado.zona}` : `Desembolsos por agencia: ${estado.zona}`,
    sub: conMeta ? contarAtrasados(atras, agencias.length, "agencias", "su meta del mes") : "2025 no tiene meta",
    columnas: conMeta ? ["Mes", "Semana"] : [],
    referencia: aFila({ ...total, AvanceSemanaPct: total.AvancePct }, `Toda ${estado.zona}`),
    filas: visibles,
    resto: resumirOcultas(ocultas, conMeta),
  };
}

/**
 * La línea que resume las agencias que no se muestran, con la primera de ellas como tope.
 * @param {{barra: number, rotulo: string}[]} ocultas - sus filas, en el orden del ranking.
 * @param {boolean} conMeta - si el año tiene meta.
 * @returns {string} el texto, vacío si se muestran todas.
 */
function resumirOcultas(ocultas, conMeta) {
  if (!ocultas.length) {
    return "";
  }
  const inicio = `y ${ocultas.length} agencias más`;
  const [{ barra, rotulo }] = ocultas;
  if (!conMeta) {
    return `${inicio}, con ${rotulo} M o menos`;
  }
  return barra < 0 && !esCero(barra)
    ? `${inicio}: a ninguna le faltan más de ${formatear(-barra)} M`
    : `${inicio}, todas en su meta`;
}

/**
 * El eje común de las barras: el cero va donde deja entrar a la que más falta y a la que más sobra.
 * @param {{barra: number}[]} filas - las filas del ranking.
 * @returns {{cero: number, escala: number}} la x del cero y los px por millón.
 */
function armarEje(filas) {
  const falta = Math.max(0, ...filas.map((fila) => -fila.barra));
  const sobra = Math.max(0, ...filas.map((fila) => fila.barra));
  const escala = (ANCHO_BARRAS_ZONA - 2 * MARGEN_CIFRA_BARRA) / (falta + sobra || 1);
  return { cero: MARGEN_CIFRA_BARRA + falta * escala, escala };
}

/**
 * Una fila del ranking: nombre, barra desde el cero con su cifra, y sus avances.
 * @param {object} fila - fila del ranking.
 * @param {{cero: number, escala: number}} eje - el eje común.
 * @param {number} alto - el alto de la fila.
 * @param {string} tipo - referencia, foco, elegida o vacío.
 * @returns {string} el marcado de la fila.
 */
function filaRanking(fila, eje, alto, tipo) {
  const esReferencia = tipo === "referencia";
  // El total va sin barra: su escala aplastaría la de sus partes.
  const largo = esReferencia ? 0 : Math.max(1, Math.abs(fila.barra) * eje.escala);
  const grosor = Math.max(8, Math.min(18, alto - 10));
  const centro = alto / 2;
  const haciaIzquierda = fila.barra < 0;
  const x = haciaIzquierda ? eje.cero - largo : eje.cero;
  const xRotulo = haciaIzquierda ? x - 6 : x + largo + 6;
  const barra = esReferencia
    ? ""
    : `<rect class="barra-${tipo || "normal"}" x="${x}" y="${centro - grosor / 2}" width="${largo}" height="${grosor}" rx="2"/>`;
  return (
    `<div class="fila-ranking ${tipo}" style="height:${alto}px"><span class="nombre-ranking">${escapar(fila.nombre)}</span>` +
    `<svg width="${ANCHO_BARRAS_ZONA}" height="${alto}" aria-hidden="true">${barra}` +
    `<line class="cero" x1="${eje.cero}" x2="${eje.cero}" y1="0" y2="${alto}"/>` +
    `<text class="rotulo-barra" x="${xRotulo}" y="${centro + 4}" text-anchor="${haciaIzquierda ? "end" : "start"}">${fila.rotulo}</text></svg>` +
    fila.cifras
      .map((cifra, indice) => `<span class="cifra-ranking num${indice ? " suave" : ""}">${cifra}</span>`)
      .join("") +
    "</div>"
  );
}

/**
 * El encabezado del ranking: hacia dónde falta y hacia dónde sobra, y los dos avances.
 * @param {string[]} columnas - los nombres de los avances.
 * @param {{cero: number}} eje - el eje común.
 * @returns {string} el marcado.
 */
function encabezadoRanking(columnas, eje) {
  const sentidos = columnas.length
    ? `<text class="eje" x="${eje.cero - 8}" y="13" text-anchor="end">Falta, en M</text><text class="eje" x="${eje.cero + 8}" y="13">Sobra</text>`
    : `<text class="eje" x="${eje.cero}" y="13">En M</text>`;
  return (
    `<div class="fila-ranking encabezado"><span class="nombre-ranking"></span><svg width="${ANCHO_BARRAS_ZONA}" height="18">${sentidos}</svg>` +
    columnas.map((columna) => `<span class="cifra-ranking">${columna}</span>`).join("") +
    "</div>"
  );
}

/**
 * Las llamadas del lunes: qué cruce de zona y producto revisar, qué cambió y en cuántas semanas quedó atrás.
 * @param {{titulo: string, motivo: string, bajoMeta: boolean[]}[]} llamadas - de armarLlamadas.
 * @returns {string} el marcado del bloque.
 */
function dibujarLlamadas(llamadas) {
  const cuerpo = llamadas
    .map(({ titulo, motivo, bajoMeta }) => {
      const cuadros = bajoMeta.map((atras) => `<i class="${atras ? "atras" : ""}"></i>`).join("");
      const cuenta = bajoMeta.filter(Boolean).length;
      return (
        `<li class="llamada" style="height:${ALTO_LLAMADA}px"><b class="num">${escapar(titulo)}</b>` +
        `<span class="racha" aria-hidden="true">${cuadros}</span><span class="motivo num" data-prosa>${escapar(motivo)}</span>` +
        `<span class="etq num cuenta">Bajo su meta: ${cuenta} de ${bajoMeta.length} semanas</span></li>`
      );
    })
    .join("");
  const vacio = '<li class="llamada etq">Ninguna: todos llegaron a su meta de la semana.</li>';
  return `<div class="llamadas" data-bloque="llamadas"><h2>Llamadas del lunes</h2><ul>${cuerpo || vacio}</ul></div>`;
}

/**
 * El panel de la brecha por zona o por agencia, con las llamadas del lunes debajo. La zona se elige en el riel.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {string[]} foco - los nombres que van en color.
 * @returns {string} el marcado del panel.
 */
function dibujarRanking(datos, estado, semana, foco) {
  const { titulo, sub, columnas, referencia, filas, resto } = estado.zona
    ? leerAgencias(datos, estado, semana)
    : leerZonas(datos, estado, semana, foco);
  const llamadas = semana.ConMeta ? armarLlamadas(datos, estado, semana, semanasHasta(datos, semana)) : [];
  const altoLlamadas = semana.ConMeta ? ALTO_CABEZA_LLAMADAS + ALTO_LLAMADA * Math.max(1, llamadas.length) : 0;
  const lineas = filas.length + (resto ? 2 : 1);
  const alto = Math.min(ALTO_MAXIMO_FILA, Math.floor((ALTO_UTIL_RANKING - altoLlamadas) / lineas));
  const eje = armarEje(filas);
  const contenido =
    `<h2>${escapar(titulo)}</h2><p class="sub" data-prosa>${escapar(sub)}</p>` +
    `<div class="ranking${estado.zona ? " agencias" : ""}">${encabezadoRanking(columnas, eje)}` +
    filaRanking(referencia, eje, alto, "referencia") +
    filas.map((fila) => filaRanking(fila, eje, alto, fila.tipo)).join("") +
    (resto ? `<p class="etq resto num" style="height:${alto}px">${escapar(resto)}</p>` : "") +
    `</div>${semana.ConMeta ? dibujarLlamadas(llamadas) : ""}`;
  return caja(PANEL_ZONAS, contenido, "superficie panel", 'data-bloque="zonas"');
}

// Solicitudes de la semana

/**
 * Qué paso del recorrido va en color: la tasa que más cae frente al año pasado.
 * @param {object} solicitud - fila de solicitudes.
 * @param {boolean} seCompara - si ya se compara con el año pasado.
 * @returns {string} Aprobadas, Desembolsadas o vacío.
 */
function pasoEnFoco(solicitud, seCompara) {
  if (!seCompara) {
    return "";
  }
  const caidas = [
    ["Aprobadas", solicitud.AprobacionPct - solicitud.AprobacionPyPct],
    ["Desembolsadas", solicitud.ConversionPct - solicitud.ConversionPyPct],
  ].sort((a, b) => a[1] - b[1]);
  return caidas[0][1] < 0 ? caidas[0][0] : "";
}

/**
 * La nota de una tasa: su base, y el chip con el año pasado si ya se compara.
 * @param {string} base - de qué paso sale el porcentaje.
 * @param {number|null} tasa - la tasa.
 * @param {number|null} previa - la del año pasado.
 * @param {boolean} seCompara - si ya se compara.
 * @returns {string} el marcado.
 */
function notaTasa(base, tasa, previa, seCompara) {
  if (tasa === null) {
    return '<span class="etq">Aún sin casos para calcularlo</span>';
  }
  const texto = `<span class="etq num"><b>${porcentaje(tasa)}</b> ${base}</span>`;
  if (!seCompara || previa === null) {
    return texto;
  }
  const delta = tasa - previa;
  return texto + chipVarianza(delta, `puntos ${VS_ANIO_PASADO}`);
}

/**
 * El panel de las solicitudes que entraron en la semana, de la entrada al desembolso. Solo recibe filtros.
 * @param {object} semana - la semana elegida.
 * @param {object} solicitud - fila de solicitudes.
 * @returns {string} el marcado del panel.
 */
function dibujarSolicitudes(semana, solicitud) {
  const { decididaPct, esMadura } = madurez(solicitud);
  const seCompara = esMadura && semana.ConPy;
  const foco = pasoEnFoco(solicitud, seCompara);
  const pasos = [
    ["Recibidas", solicitud.Ingresadas, '<span class="etq">en la semana</span>'],
    [
      "Con respuesta",
      solicitud.Decididas,
      `<span class="etq num"><b>${porcentaje(decididaPct)}</b> de las recibidas</span>${esMadura ? "" : avisoMadurez(decididaPct)}`,
    ],
    [
      "Aprobadas",
      solicitud.Aprobadas,
      notaTasa("de las que ya tienen respuesta", solicitud.AprobacionPct, solicitud.AprobacionPyPct, seCompara),
    ],
    [
      "Desembolsadas",
      solicitud.Desembolsadas,
      notaTasa("de las aprobadas que ya se resolvieron", solicitud.ConversionPct, solicitud.ConversionPyPct, seCompara),
    ],
  ];
  const escala = ANCHO_BARRAS_SOLICITUD / Math.max(solicitud.Ingresadas, 1);
  const filas = pasos
    .map(([paso, total, nota]) => {
      const clase = paso === foco ? "foco" : "contexto";
      const atenuada = !esMadura && paso !== "Recibidas" ? " atenuado" : "";
      return (
        `<div class="paso${atenuada}"><span class="nombre-paso">${paso}</span>` +
        `<svg width="${ANCHO_BARRAS_SOLICITUD}" height="26" aria-hidden="true"><rect class="${clase}" x="0" y="2" width="${Math.max(2, total * escala)}" height="22" rx="3"/></svg>` +
        `<span class="cifra-paso num">${entero(total)}</span><span class="nota-paso">${nota}</span></div>`
      );
    })
    .join("");
  const contenido =
    "<h2>Avance de las solicitudes</h2>" +
    `<p class="sub">Las recibidas en la semana, según su estado al ${FECHA_CORTE}</p><div class="pasos">${filas}</div>`;
  return caja(PANEL_SOLICITUDES, contenido, "superficie panel", 'data-bloque="solicitudes"');
}

// Página

/**
 * El contexto de la página: la semana, con qué se compara y la unidad, dichos una sola vez.
 * @param {object} semana - la semana elegida.
 * @returns {string} el texto.
 */
function armarContexto(semana) {
  const rango = `Semana del ${fechaCorta(semana.Inicio)} al ${fechaCompleta(semana.Fin)}`;
  return semana.ConMeta
    ? `${rango} vs su meta y el año pasado. Montos en millones de soles.`
    : `${rango}, sin meta ni año pasado para comparar. Montos en millones de soles.`;
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {{titular: string, contexto: string, contenido: string}} los textos y el marcado de la página.
 */
export function dibujarMetas(datos, estado) {
  const semana = leerSemana(datos, estado.semana);
  const avance = celda(datos, "avance", semana.Clave, estado.zona, estado.producto);
  const solicitud = celda(datos, "solicitudes", semana.Clave, estado.zona, estado.producto);
  const { titular, foco } = leerSemanaMetas(datos, estado, semana, avance);
  return {
    titular,
    contexto: armarContexto(semana),
    contenido:
      dibujarTarjetas(datos, estado, { semana, avance, solicitud }) +
      dibujarFotos(datos, estado, semana, foco) +
      dibujarRanking(datos, estado, semana, foco) +
      dibujarSolicitudes(semana, solicitud),
  };
}
