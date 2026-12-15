// Propósito : dibuja la página 1, metas de la semana: cuatro tarjetas con minigráfica (semana, mes a la fecha,
//             solicitudes y aprobación), la fila de fotos de producto que filtra la página, el avance por zona (o
//             por agencia de la zona elegida) y las solicitudes de la semana, de la entrada al desembolso.
// Entradas  : datos.json (semanas, prorrateo, avance, agencias y solicitudes), el estado de la URL y los colores
//             de los tokens.
// Salidas   : el titular, la bajada y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  FECHA_CORTE,
  PRODUCTOS,
  ZONAS,
  avisoMadurez,
  caja,
  celda,
  chipVarianza,
  chispa,
  enlace,
  escapar,
  fechaCompleta,
  fechaCorta,
  formatear,
  leerSemana,
  madurez,
  nombreMes,
  porcentaje,
  rangoSemana,
  semanasHasta,
} from "./comun.js";

const COLUMNAS = [272, 681, 1090, 1499];
const ANCHO_COLUMNA = 397;
const FILA_TARJETAS = { y: 120, h: 172 };
const CABEZA_PRODUCTOS = { x: 272, y: 306, w: 1624, h: 28 };
const FILA_FOTOS = { y: 342, h: 234 };
const PANEL_ZONAS = { x: 272, y: 592, w: 806, h: 440 };
const PANEL_SOLICITUDES = { x: 1090, y: 592, w: 806, h: 440 };
const CHISPA = { ancho: 140, alto: 44 };
const ANCHO_BARRAS_ZONA = 430;
// Ancho medio de una letra de la anotación, para saber si entra pasada la meta.
const ANCHO_LETRA_NOTA = 7;
const SIN_COMPARACION = "Sin comparación: 2024 no está en el reporte";
const ALTO_UTIL_RANKING = 330;
const ALTO_MAXIMO_FILA = 46;
// Una operación grande lleva la semana de una agencia sobre 500 %: el eje se corta y la cifra va en la columna.
const TECHO_RANKING = 260;
const MAXIMO_AGENCIAS = 12;
const ANCHO_BARRAS_SOLICITUD = 440;
const LARGO_MAXIMO_TITULAR = 90;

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
 * Columnas de las semanas del mes: real contra meta, con la elegida en color.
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
 * @param {string} texto - la variación escrita.
 * @returns {string} el chip o la nota.
 */
function comparacion(semana, delta, texto) {
  return semana.ConPy ? chipVarianza(delta, texto) : `<span class="etq">${SIN_COMPARACION}</span>`;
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
  const variacion = `${formatear(Math.abs(avance.VariacionPyPct ?? 0), 1)} % contra el año pasado`;
  if (!semana.ConMeta) {
    return { semana: sinMeta + comparacion(semana, avance.VariacionPyPct, variacion), mes: sinMeta };
  }
  return {
    semana:
      `<span><b>${porcentaje(avance.AvancePct)}</b> de la meta: ${formatear(avance.MetaCorte, 1)}</span>` +
      comparacion(semana, avance.VariacionPyPct, variacion),
    mes: `<span><b>${porcentaje(avance.AvanceMesPct)}</b> de la meta a la fecha: ${formatear(avance.MetaMes, 1)}</span>`,
  };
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
  const diferencia = solicitud.AprobacionPct - previo;
  return chipVarianza(
    diferencia,
    `${formatear(Math.abs(diferencia), 1)} puntos contra el año pasado: ${porcentaje(previo)}`,
  );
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
  const ticket = (1000 * avance.Monto) / avance.Operaciones;
  const delMes = serie.semanas
    .map((otra, indice) => ({ otra, fila: serie.avance[indice] }))
    .filter(({ otra }) => otra.Mes === semana.Mes);
  const mes = nombreMes(semana);
  const lineas = lineasDesembolso(semana, avance);
  const { decididaPct, esMadura } = madurez(solicitud);
  const tasa = solicitud.AprobacionPct;
  const variacionIngresadas = solicitud.VariacionIngresadasPyPct;
  const contenidos = [
    tarjeta({
      etiqueta: "Desembolsado en la semana",
      leyenda: semana.ConMeta ? "real y meta" : "por semana",
      cifra: `${formatear(avance.Monto, 1)}<small>M</small>`,
      grafico: chispa(
        serie.avance.map((fila) => fila.Monto),
        semana.ConMeta ? serie.avance.map((fila) => fila.MetaCorte) : [],
        CHISPA,
      ),
      linea: lineas.semana,
      detalle: `${formatear(avance.Operaciones, 0)} operaciones; monto promedio ${formatear(ticket, 1)} K`,
    }),
    tarjeta({
      etiqueta: `Desembolsado en ${mes}, al ${fechaCorta(semana.FinMes)}`,
      leyenda: "semanas del mes",
      cifra: `${formatear(avance.MontoMes, 1)}<small>M</small>`,
      grafico: columnasMes(
        delMes.map(({ otra }) => otra),
        delMes.map(({ fila }) => fila),
        semana.ConMeta,
      ),
      linea: lineas.mes,
      detalle: `${formatear(avance.OperacionesMes, 0)} operaciones`,
    }),
    tarjeta({
      etiqueta: "Solicitudes que entraron",
      leyenda: "por semana",
      cifra: formatear(solicitud.Ingresadas, 0),
      grafico: chispa(
        serie.solicitudes.map((fila) => fila.Ingresadas),
        [],
        CHISPA,
      ),
      linea: comparacion(
        semana,
        variacionIngresadas,
        `${formatear(Math.abs(variacionIngresadas ?? 0), 1)} % contra el año pasado: ${formatear(solicitud.IngresadasPy ?? 0, 0)}`,
      ),
      detalle: `${formatear(decididaPct, 0)} % ya tiene respuesta: ${formatear(solicitud.Decididas, 0)}`,
    }),
    tarjeta({
      etiqueta: "Solicitudes aprobadas",
      leyenda: "por semana",
      cifra: tasa === null ? "Sin respuestas" : `${formatear(tasa, 1)}<small>%</small>`,
      grafico: chispa(
        serie.solicitudes.map((fila) => fila.AprobacionPct ?? 0),
        [],
        CHISPA,
      ),
      linea: lineaAprobacion(semana, solicitud),
      detalle: `${formatear(solicitud.Aprobadas, 0)} de ${formatear(solicitud.Decididas, 0)} con respuesta`,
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
 * La fila de fotos de producto: cada una filtra la página y otro clic lo quita.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {string} el encabezado y las 4 tarjetas.
 */
function dibujarFotos(datos, estado, semana) {
  const filas = PRODUCTOS.map((producto) => celda(datos, "avance", semana.Clave, estado.zona, producto));
  const techo = semana.ConMeta
    ? Math.max(110, ...filas.map((fila) => fila.AvancePct + 4))
    : Math.max(...filas.map((fila) => fila.Monto)) * 1.05;
  const cabeza = caja(
    CABEZA_PRODUCTOS,
    `<h2>Por producto${estado.zona ? `, ${escapar(estado.zona)}` : ""}</h2>` +
      '<span class="etq" data-prosa>Un clic en la foto filtra la página; otro lo quita</span>',
    "cabeza-seccion",
  );
  const tarjetas = PRODUCTOS.map((producto, indice) => {
    const fila = filas[indice];
    const esElegida = estado.producto === producto;
    const atenuada = estado.producto && !esElegida ? " atenuada" : "";
    const largo = semana.ConMeta ? fila.AvancePct : fila.Monto;
    const meta = semana.ConMeta ? `<span class="meta" style="left:${(100 / techo) * 100}%"></span>` : "";
    const avance = semana.ConMeta ? `${porcentaje(fila.AvancePct)} de su meta` : "2025 no tiene meta";
    const variacion = semana.ConPy
      ? chipVarianza(fila.VariacionPyPct, `${formatear(Math.abs(fila.VariacionPyPct), 1)} %`)
      : '<span class="etq">sin comparación</span>';
    const href = enlace(estado, { producto: esElegida ? "" : producto }, "p1");
    const contenido =
      `<a class="tarjeta-foto" href="${href}" aria-pressed="${esElegida}">` +
      `<img src="fotos/recortes/${producto.toLowerCase()}.jpg" alt="">` +
      `<span class="cuerpo"><span class="nombre">${producto}<span class="casilla"></span></span>` +
      `<span class="valor"><span class="cifra-media num">${formatear(fila.Monto, 1)}<small>M</small></span><span class="etq num">${avance}</span></span>` +
      `<span class="pista"><span class="barra" style="width:${Math.min(100, (largo / techo) * 100)}%"></span>${meta}</span>` +
      `<span class="pie-foto"><span class="etq">contra el año pasado</span>${variacion}</span></span></a>`;
    return caja(
      { x: COLUMNAS[indice], y: FILA_FOTOS.y, w: ANCHO_COLUMNA, h: FILA_FOTOS.h },
      contenido,
      `superficie categoria${esElegida ? " elegida" : ""}${atenuada}`,
      indice === 0 ? 'data-bloque="fotos"' : "",
    );
  }).join("");
  return cabeza + tarjetas;
}

// Avance por zona o por agencia

/**
 * Las filas del ranking: zonas por la semana o, con zona elegida, sus agencias por el mes a la fecha. Sin meta
 * (2025) ordena por el monto. El ranking de agencias no baja a producto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{referencia: object, filas: object[], porAgencia: boolean}} la fila de referencia y las demás, de
 *   menor a mayor.
 */
function filasRanking(datos, estado, semana) {
  const conMeta = semana.ConMeta;
  if (!estado.zona) {
    const aFila = (fila, nombre) => ({
      nombre,
      barra: conMeta ? fila.AvancePct : fila.Monto,
      punto: null,
      cifras: conMeta ? [porcentaje(fila.AvancePct), porcentaje(fila.AvanceMesPct)] : [formatear(fila.Monto, 1), ""],
    });
    const filas = ZONAS.map((zona) => aFila(celda(datos, "avance", semana.Clave, zona, estado.producto), zona)).sort(
      (a, b) => a.barra - b.barra,
    );
    return {
      referencia: aFila(celda(datos, "avance", semana.Clave, "", estado.producto), "Toda la red"),
      filas,
      porAgencia: false,
      resto: "",
    };
  }
  const total = celda(datos, "avance", semana.Clave, estado.zona, "");
  const filas = datos.consultas.agencias
    .filter((agencia) => agencia.Clave === semana.Clave && agencia.Zona === estado.zona)
    .map((agencia) => ({
      ...filaAgencia(agencia, conMeta),
      nombre: agencia.CodigoAgencia,
      esElegida: agencia.CodigoAgencia === estado.agencia,
    }))
    .sort((a, b) => a.barra - b.barra);
  // Las más atrás son las que se llaman: el resto se resume en una línea, y la elegida siempre se ve.
  const elegida = filas.findIndex((fila) => fila.esElegida);
  const visibles = filas.slice(0, MAXIMO_AGENCIAS);
  if (elegida >= MAXIMO_AGENCIAS) {
    visibles[MAXIMO_AGENCIAS - 1] = filas[elegida];
  }
  const ocultas = filas.filter((fila) => !visibles.includes(fila));
  const menor = Math.min(...ocultas.map((fila) => fila.barra));
  const sobre = conMeta ? `${porcentaje(menor)} en el mes` : `${formatear(menor, 1)} M en la semana`;
  const resto = ocultas.length ? `y ${ocultas.length} agencias más, todas sobre ${sobre}` : "";
  const referencia = {
    ...filaAgencia({ AvanceMesPct: total.AvanceMesPct, AvanceSemanaPct: total.AvancePct, Monto: total.Monto }, conMeta),
    nombre: `Toda ${estado.zona}`,
  };
  return { referencia, filas: visibles, porAgencia: true, resto };
}

/**
 * Una fila del ranking: nombre, barra con la meta punteada, punto de la semana si lo hay y sus cifras.
 * @param {object} fila - fila del ranking.
 * @param {{escala: number, techo: number, alto: number, conMeta: boolean}} eje - escala del ranking.
 * @param {string} tipo - referencia, foco, elegida o vacío.
 * @param {string} nota - anotación junto a la barra.
 * @returns {string} el marcado de la fila.
 */
function filaRanking(fila, eje, tipo, nota) {
  const largo = fila.barra === null ? 0 : Math.min(fila.barra, eje.techo) * eje.escala;
  const grosor = Math.max(8, Math.min(20, eje.alto - 14));
  const centro = eje.alto / 2;
  const meta = eje.conMeta
    ? `<line class="meta" x1="${100 * eje.escala}" x2="${100 * eje.escala}" y1="2" y2="${eje.alto - 2}"/>`
    : "";
  let punto = "";
  if (fila.punto !== null) {
    const x = Math.min(fila.punto, eje.techo) * eje.escala;
    // Un punto fuera del eje se dibuja en el borde como triángulo: la cifra exacta va en la columna.
    punto =
      fila.punto > eje.techo
        ? `<path class="punto" d="M${x - 8} ${centro - 5}L${x} ${centro}L${x - 8} ${centro + 5}Z"/>`
        : `<circle class="punto" cx="${x}" cy="${centro}" r="4.5"/>`;
  }
  // La anotación va pasada la línea de la meta, para no cruzarla; si ahí no entra, va dentro de la barra.
  const inicioNota = Math.max(largo, eje.conMeta ? 100 * eje.escala : 0) + 10;
  const entraFuera = inicioNota + nota.length * ANCHO_LETRA_NOTA <= ANCHO_BARRAS_ZONA;
  const anotacion = !nota
    ? ""
    : entraFuera
      ? `<text class="anota" x="${inicioNota}" y="${centro + 4}">${escapar(nota)}</text>`
      : `<text class="anota dentro" x="10" y="${centro + 4}">${escapar(nota)}</text>`;
  const barras =
    `<svg width="${ANCHO_BARRAS_ZONA}" height="${eje.alto}" aria-hidden="true">` +
    `<rect class="barra-${tipo || "normal"}" x="0" y="${centro - grosor / 2}" width="${largo}" height="${grosor}" rx="3"/>${meta}${punto}${anotacion}</svg>`;
  return (
    `<div class="fila-ranking ${tipo}" style="height:${eje.alto}px"><span class="nombre-ranking">${escapar(fila.nombre)}</span>${barras}` +
    fila.cifras
      .map((cifra, indice) => `<span class="cifra-ranking num${indice ? " suave" : ""}">${cifra}</span>`)
      .join("") +
    "</div>"
  );
}

/**
 * Barra, punto y cifras de una agencia: con meta, el mes a la fecha y la semana como punto; sin meta, el monto de
 * la semana, como en el ranking de zonas.
 * @param {{AvanceMesPct: number, AvanceSemanaPct: number, Monto: number}} agencia - su fila de avance.
 * @param {boolean} conMeta - si el año tiene meta.
 * @returns {{barra: number, punto: ?number, cifras: string[]}} lo que dibuja la fila.
 */
function filaAgencia(agencia, conMeta) {
  if (!conMeta) {
    return { barra: agencia.Monto, punto: null, cifras: [formatear(agencia.Monto, 1), ""] };
  }
  return {
    barra: agencia.AvanceMesPct,
    punto: agencia.AvanceSemanaPct,
    cifras: [porcentaje(agencia.AvanceMesPct), porcentaje(agencia.AvanceSemanaPct)],
  };
}

/**
 * Título, subtítulo y columnas del ranking, según muestre zonas o agencias y haya o no meta.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {boolean} porAgencia - si muestra las agencias de una zona.
 * @returns {{titulo: string, sub: string, columnas: string[]}} los textos.
 */
function textosRanking(estado, semana, porAgencia) {
  if (porAgencia && !semana.ConMeta) {
    return {
      titulo: `Desembolsado en la semana, agencias de ${estado.zona}`,
      sub: "2025 no tiene meta: de menor a mayor monto",
      columnas: ["Real", ""],
    };
  }
  if (porAgencia) {
    return {
      titulo: `Avance del mes contra la meta, agencias de ${estado.zona}`,
      sub: "Barra, el mes; punto, la semana; todos los productos",
      columnas: ["Mes", "Semana"],
    };
  }
  if (!semana.ConMeta) {
    return {
      titulo: "Desembolsado en la semana, por zona",
      sub: "2025 no tiene meta: de menor a mayor monto",
      columnas: ["Real", ""],
    };
  }
  return {
    titulo: "Avance contra la meta, por zona",
    sub: "En color, la zona más lejos de la meta punteada",
    columnas: ["Semana", "Mes"],
  };
}

/**
 * Cómo se marca una fila: la agencia elegida, la más atrasada en foco o ninguna.
 * @param {object} fila - fila del ranking.
 * @param {boolean} esPrimera - si es la primera, la más atrasada.
 * @param {boolean} hayFoco - si la página pone en foco a la más atrasada.
 * @returns {string} elegida, foco o vacío.
 */
function tipoFila(fila, esPrimera, hayFoco) {
  if (fila.esElegida) {
    return "elegida";
  }
  return esPrimera && hayFoco ? "foco" : "";
}

/**
 * El panel del avance por zona o por agencia. Solo recibe filtros: la zona se elige en el riel.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{marcado: string, peor: object}} el panel y la fila más atrás.
 */
function dibujarRanking(datos, estado, semana) {
  const { referencia, filas, porAgencia, resto } = filasRanking(datos, estado, semana);
  if (!semana.ConMeta) {
    referencia.barra = null;
  }
  const maximo = Math.max(...filas.map((fila) => fila.barra), referencia.barra ?? 0);
  const techo = semana.ConMeta
    ? Math.min(TECHO_RANKING, Math.max(110, Math.ceil(maximo / 10) * 10 + 10))
    : maximo * 1.15;
  const alto = Math.min(ALTO_MAXIMO_FILA, Math.floor(ALTO_UTIL_RANKING / (filas.length + (resto ? 2 : 1))));
  const eje = { escala: ANCHO_BARRAS_ZONA / techo, techo, alto, conMeta: semana.ConMeta };
  const peor = filas[0];
  const algunaAtras = semana.ConMeta && peor.barra < 100;
  const { titulo, sub, columnas } = textosRanking(estado, semana, porAgencia);
  const hayFoco = algunaAtras && !estado.agencia;
  const cuerpo = filas
    .map((fila, indice) => {
      const tipo = tipoFila(fila, indice === 0, hayFoco);
      const nota = tipo === "foco" && !porAgencia ? "la más lejos de su meta" : "";
      return filaRanking(fila, eje, tipo, nota);
    })
    .join("");
  const contenido =
    `<h2>${escapar(titulo)}</h2><p class="sub" data-prosa>${escapar(sub)}</p>` +
    `<div class="ranking${porAgencia ? " agencias" : ""}"><div class="fila-ranking encabezado"><span class="nombre-ranking"></span><span style="width:${ANCHO_BARRAS_ZONA}px"></span>` +
    columnas.map((columna) => `<span class="cifra-ranking">${columna}</span>`).join("") +
    `</div>${filaRanking(referencia, eje, "referencia", "")}${cuerpo}` +
    (resto ? `<p class="etq resto" style="height:${alto}px">${escapar(resto)}</p>` : "") +
    "</div>";
  return { marcado: caja(PANEL_ZONAS, contenido, "superficie panel", 'data-bloque="zonas"'), peor, algunaAtras };
}

// Solicitudes de la semana

/**
 * Qué paso del recorrido va en color: la tasa que más cae contra el año pasado.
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
 * La nota de una tasa: su base, y el chip contra el año pasado si ya se compara.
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
  return texto + chipVarianza(delta, `${formatear(Math.abs(delta), 1)} puntos contra el año pasado`);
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
    ["Entraron", solicitud.Ingresadas, '<span class="etq">en la semana</span>'],
    [
      "Tienen respuesta",
      solicitud.Decididas,
      `<span class="etq num"><b>${formatear(decididaPct, 0)} %</b> de las que entraron</span>${esMadura ? "" : avisoMadurez(decididaPct)}`,
    ],
    [
      "Aprobadas",
      solicitud.Aprobadas,
      notaTasa("de las que tienen respuesta", solicitud.AprobacionPct, solicitud.AprobacionPyPct, seCompara),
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
      const atenuada = !esMadura && paso !== "Entraron" ? " atenuado" : "";
      return (
        `<div class="paso${atenuada}"><span class="nombre-paso">${paso}</span>` +
        `<svg width="${ANCHO_BARRAS_SOLICITUD}" height="26" aria-hidden="true"><rect class="${clase}" x="0" y="2" width="${Math.max(2, total * escala)}" height="22" rx="3"/></svg>` +
        `<span class="cifra-paso num">${formatear(total, 0)}</span><span class="nota-paso">${nota}</span></div>`
      );
    })
    .join("");
  const contenido =
    "<h2>Solicitudes de la semana, de la entrada al desembolso</h2>" +
    `<p class="sub" data-prosa>Cada paso, sobre el anterior; estado al ${FECHA_CORTE}</p><div class="pasos">${filas}</div>`;
  return caja(PANEL_SOLICITUDES, contenido, "superficie panel", 'data-bloque="solicitudes"');
}

// Página

/**
 * Quién es el sujeto del titular según los filtros.
 * @param {object} estado - estado de la URL.
 * @returns {string} la red, la zona, el producto o el producto en la zona.
 */
function sujetoTitular(estado) {
  if (estado.zona && estado.producto) {
    return `${estado.producto} en ${estado.zona}`;
  }
  return estado.zona || estado.producto || "La red";
}

/**
 * Titular de hallazgo de la página 1: la primera variante que entra en 90 caracteres.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - fila de avance de los filtros.
 * @param {object} estado - estado de la URL.
 * @param {{peor: object, algunaAtras: boolean}} ranking - la fila más atrás y si alguna quedó bajo su meta.
 * @returns {string} el titular.
 */
export function armarTitularMetas(semana, avance, estado, { peor, algunaAtras }) {
  const sujeto = sujetoTitular(estado);
  let variantes;
  if (!semana.ConMeta) {
    variantes = [
      `${sujeto} desembolsó ${formatear(avance.Monto, 1)} M en la semana del ${rangoSemana(semana)}; 2025 no tiene meta`,
      `${sujeto} desembolsó ${formatear(avance.Monto, 1)} M en la semana; 2025 no tiene meta`,
    ];
  } else {
    const inicio = `${sujeto} llegó al ${porcentaje(avance.AvancePct)} de su meta de la semana`;
    if (estado.zona) {
      variantes = [
        `${inicio}; ${peor.nombre} va más atrás en el mes, con ${peor.cifras[0]}`,
        `${inicio}; ${peor.nombre} va más atrás en el mes`,
        inicio,
      ];
    } else if (algunaAtras) {
      variantes = [`${inicio}; ${peor.nombre}, al ${peor.cifras[0]}`, inicio];
    } else {
      variantes = [`${inicio}; todas las zonas pasaron su meta`, inicio];
    }
  }
  return variantes.find((texto) => texto.length <= LARGO_MAXIMO_TITULAR) ?? variantes[variantes.length - 1];
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {{titular: string, bajada: string, contenido: string}} los textos y el marcado de la página.
 */
export function dibujarMetas(datos, estado) {
  const semana = leerSemana(datos, estado.semana);
  const avance = celda(datos, "avance", semana.Clave, estado.zona, estado.producto);
  const solicitud = celda(datos, "solicitudes", semana.Clave, estado.zona, estado.producto);
  const ranking = dibujarRanking(datos, estado, semana);
  return {
    titular: armarTitularMetas(semana, avance, estado, ranking),
    bajada: `Semana del ${fechaCorta(semana.Inicio)} al ${fechaCompleta(semana.Fin)}, en millones de soles`,
    contenido:
      dibujarTarjetas(datos, estado, { semana, avance, solicitud }) +
      dibujarFotos(datos, estado, semana) +
      ranking.marcado +
      dibujarSolicitudes(semana, solicitud),
  };
}
