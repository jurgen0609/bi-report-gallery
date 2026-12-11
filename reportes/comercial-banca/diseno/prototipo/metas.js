// Propósito : dibuja la página 1, metas de la semana: cuatro tarjetas (semana, mes a la fecha, solicitudes y
//             aprobación), el ranking de avance por zona o por agencia, el embudo de la cohorte y el avance por
//             producto, filtrados por la semana, la zona y el producto elegidos.
// Entradas  : datos.json (semanas, prorrateo, avance, agencias y solicitudes), el estado de la URL y los colores
//             de los tokens.
// Salidas   : el titular de hallazgo y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  FECHA_CORTE,
  PRODUCTOS,
  ZONAS,
  avisoMadurez,
  caja,
  celda,
  colorVarianza,
  conSigno,
  enlace,
  escapar,
  fechaCorta,
  formatear,
  leerSemana,
  madurez,
  MESES,
  nombreSemana,
  patronRayado,
  porcentaje,
  UMBRAL_MADUREZ,
} from "./comun.js";

const FILA_TARJETAS = { x: 24, y: 168, ancho: 459, canaleta: 12, h: 192 };
const PANEL_RANKING = { x: 24, y: 372, w: 930, h: 672 };
const PANEL_EMBUDO = { x: 966, y: 372, w: 930, h: 330 };
const PANEL_PRODUCTO = { x: 966, y: 714, w: 930, h: 330 };
const ANCHO_BARRA_TARJETA = 419;
const ALTO_UTIL_RANKING = 520;
const ALTO_MAXIMO_FILA = 72;
const ANCHO_BARRAS_RANKING = 492;
// Una operación grande lleva la semana de una agencia sobre 500 %: el eje se corta y la cifra va en la columna.
const TECHO_RANKING = 260;
const ANCHO_BARRAS_PRODUCTO = 470;
const ANCHO_BARRAS_EMBUDO = 330;

// Tarjetas

/**
 * Barra de una tarjeta: el valor en sólido y la referencia como marca vertical.
 * @param {number} valor - lo real.
 * @param {number|null} referencia - meta, umbral o año anterior; null sin referencia.
 * @param {number} maximo - el valor que llena la barra.
 * @param {string} colorReferencia - color de la marca.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @param {string} [clase] - clase extra, como atenuado.
 * @returns {string} el SVG de la barra.
 */
function barraTarjeta(valor, referencia, maximo, colorReferencia, colores, clase = "") {
  const escala = ANCHO_BARRA_TARJETA / maximo;
  const marca =
    referencia === null
      ? ""
      : `<rect x="${Math.min(referencia * escala, ANCHO_BARRA_TARJETA - 3)}" y="0" width="3" height="20" fill="${colorReferencia}"/>`;
  return (
    `<svg class="barra-tarjeta ${clase}" width="${ANCHO_BARRA_TARJETA}" height="20" aria-hidden="true">` +
    `<rect x="0" y="5" width="${ANCHO_BARRA_TARJETA}" height="10" fill="${colores.lienzo}"/>` +
    `<rect x="0" y="5" width="${Math.min(valor * escala, ANCHO_BARRA_TARJETA)}" height="10" fill="${colores.principal}"/>${marca}</svg>`
  );
}

/**
 * Línea de varianza contra el año anterior, con signo y color.
 * @param {string} texto - la varianza escrita.
 * @param {number} delta - real menos año anterior.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function lineaVarianza(texto, delta, colores) {
  return `<p class="linea-tarjeta"><span class="ref">ΔPY</span> <span class="fuerte" style="color:${colorVarianza(delta, colores)}">${escapar(texto)}</span></p>`;
}

/**
 * Por qué una semana no lleva ΔPY.
 * @param {object} semana - la semana elegida.
 * @returns {string} el marcado de la nota.
 */
function sinAnioAnterior(semana) {
  const motivo = semana.AnioIso === 2026 ? "la S01 de 2025 es parcial" : "2024 no está en el reporte";
  return `<p class="linea-tarjeta suave">Sin ΔPY: ${motivo}</p>`;
}

/**
 * Tarjeta 1: desembolsos de la semana contra su meta (o su meta a la fecha, en curso).
 * @param {object} semana - la semana elegida.
 * @param {object} avance - fila de avance.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el contenido de la tarjeta.
 */
function tarjetaSemana(semana, avance, colores) {
  const ticket = (1000 * avance.Monto) / avance.Operaciones;
  const operaciones = `<p class="linea-tarjeta">${formatear(avance.Operaciones, 0)} operaciones, ticket ${formatear(ticket, 1)} K</p>`;
  let meta = '<p class="linea-tarjeta suave">2025 no tiene meta</p>';
  if (semana.ConMeta) {
    const deQue = semana.EnCurso
      ? `de la meta a la fecha, ${semana.HabilesCorte} de ${semana.Habiles} días`
      : "de la meta";
    meta = `<p class="linea-tarjeta"><span class="fuerte">${porcentaje(avance.AvancePct)}</span> ${deQue}: ${formatear(avance.MetaCorte, 1)}</p>`;
  }
  const varianza = semana.ConPy
    ? lineaVarianza(
        `${conSigno(avance.VariacionPyPct, 1)} % contra ${formatear(avance.MontoPy, 1)}`,
        avance.VariacionPyPct,
        colores,
      )
    : sinAnioAnterior(semana);
  const barra = semana.ConMeta
    ? barraTarjeta(
        avance.Monto,
        avance.MetaCorte,
        1.15 * Math.max(avance.Monto, avance.MetaCorte),
        colores.tinta,
        colores,
      )
    : "";
  return (
    `<p class="etiqueta">Desembolsos de la semana${semana.EnCurso ? ", en curso" : ""}</p>` +
    `<p class="valor">${formatear(avance.Monto, 1)} M</p>${barra}${meta}${operaciones}${varianza}`
  );
}

/**
 * Tarjeta 2: el mes del último día hábil de la semana, hasta ese día, contra su meta.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - fila de avance.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el contenido de la tarjeta.
 */
function tarjetaMes(semana, avance, colores) {
  const mes = MESES[Number(semana.FinMes.slice(5, 7)) - 1];
  const barra = semana.ConMeta
    ? barraTarjeta(
        avance.MontoMes,
        avance.MetaMes,
        1.15 * Math.max(avance.MontoMes, avance.MetaMes),
        colores.tinta,
        colores,
      )
    : "";
  const meta = semana.ConMeta
    ? `<p class="linea-tarjeta"><span class="fuerte">${porcentaje(avance.AvanceMesPct)}</span> de la meta a la fecha: ${formatear(avance.MetaMes, 1)}</p>`
    : '<p class="linea-tarjeta suave">2025 no tiene meta</p>';
  return (
    `<p class="etiqueta">Mes a la fecha: ${mes}, al ${fechaCorta(semana.FinMes)}</p>` +
    `<p class="valor">${formatear(avance.MontoMes, 1)} M</p>${barra}${meta}` +
    `<p class="linea-tarjeta">${formatear(avance.OperacionesMes, 0)} operaciones</p>` +
    `<p class="linea-tarjeta suave">Meta del mes repartida por días hábiles</p>`
  );
}

/**
 * Tarjeta 3: solicitudes ingresadas en la semana, con la parte ya decidida contra el umbral de madurez.
 * @param {object} semana - la semana elegida.
 * @param {object} solicitud - fila de solicitudes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el contenido de la tarjeta.
 */
function tarjetaSolicitudes(semana, solicitud, colores) {
  const { decididaPct } = madurez(solicitud);
  const variacion = solicitud.VariacionIngresadasPyPct;
  const varianza = semana.ConPy
    ? lineaVarianza(`${conSigno(variacion, 1)} % contra ${formatear(solicitud.IngresadasPy, 0)}`, variacion, colores)
    : sinAnioAnterior(semana);
  return (
    `<p class="etiqueta">Solicitudes ingresadas en la semana</p>` +
    `<p class="valor">${formatear(solicitud.Ingresadas, 0)}</p>` +
    barraTarjeta(decididaPct, UMBRAL_MADUREZ, 100, colores.tinta, colores) +
    `<p class="linea-tarjeta"><span class="fuerte">${formatear(decididaPct, 0)} %</span> ya decidida; se compara desde ${UMBRAL_MADUREZ} %</p>` +
    `<p class="linea-tarjeta">${formatear(solicitud.Decididas, 0)} decididas al ${FECHA_CORTE}</p>${varianza}`
  );
}

/**
 * Tarjeta 4: tasa de aprobación contra la del año anterior; atenuada si la cohorte no maduró.
 * @param {object} semana - la semana elegida.
 * @param {object} solicitud - fila de solicitudes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el contenido de la tarjeta.
 */
function tarjetaAprobacion(semana, solicitud, colores) {
  const { decididaPct, esMadura } = madurez(solicitud);
  const tasa = solicitud.AprobacionPct;
  const hayComparacion = esMadura && semana.ConPy && tasa !== null;
  const referencia = hayComparacion ? solicitud.AprobacionPyPct : null;
  let pie = esMadura ? sinAnioAnterior(semana) : `<p class="linea-tarjeta">${avisoMadurez(decididaPct)}</p>`;
  if (hayComparacion) {
    pie =
      `<p class="linea-tarjeta">Año anterior <span class="fuerte">${porcentaje(referencia)}</span></p>` +
      lineaVarianza(`${conSigno(tasa - referencia, 1)} pp`, tasa - referencia, colores);
  }
  const valor = tasa === null ? "Sin decididas" : porcentaje(tasa);
  return (
    `<p class="etiqueta">Tasa de aprobación de la cohorte</p>` +
    `<p class="valor${esMadura ? "" : " atenuado"}">${valor}</p>` +
    barraTarjeta(tasa ?? 0, referencia, 100, colores.serieSecundaria, colores, esMadura ? "" : "atenuado") +
    `<p class="linea-tarjeta">${formatear(solicitud.Aprobadas, 0)} aprobadas de ${formatear(solicitud.Decididas, 0)} decididas</p>${pie}`
  );
}

/**
 * La fila de cuatro tarjetas.
 * @param {object} contexto - semana, avance, solicitud y colores.
 * @returns {string} el marcado de las tarjetas.
 */
function dibujarTarjetas({ semana, avance, solicitud, colores }) {
  const contenidos = [
    tarjetaSemana(semana, avance, colores),
    tarjetaMes(semana, avance, colores),
    tarjetaSolicitudes(semana, solicitud, colores),
    tarjetaAprobacion(semana, solicitud, colores),
  ];
  return contenidos
    .map((contenido, indice) => {
      const zona = {
        x: FILA_TARJETAS.x + indice * (FILA_TARJETAS.ancho + FILA_TARJETAS.canaleta),
        y: FILA_TARJETAS.y,
        w: FILA_TARJETAS.ancho,
        h: FILA_TARJETAS.h,
      };
      return caja(zona, contenido, "panel tarjeta");
    })
    .join("");
}

// Ranking de avance

/**
 * Las filas del ranking: zonas por la semana o, con zona elegida, sus agencias por el mes a la fecha. Sin meta
 * (2025) ordena por el monto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{referencia: object, filas: object[], porAgencia: boolean}} la fila de referencia y las demás, de
 *   menor a mayor, con nombre, barra, punto, cifras y enlace.
 */
function filasRanking(datos, estado, semana) {
  const conMeta = semana.ConMeta;
  if (!estado.zona) {
    const deZona = (zona) => celda(datos, "avance", semana.Clave, zona, estado.producto);
    const aFila = (fila, nombre, zona) => ({
      nombre,
      barra: conMeta ? fila.AvancePct : fila.Monto,
      punto: null,
      cifras: conMeta ? [porcentaje(fila.AvancePct), porcentaje(fila.AvanceMesPct)] : [formatear(fila.Monto, 1), ""],
      href: zona ? enlace(estado, { zona }, "p1") : "",
      zona,
    });
    const filas = ZONAS.map((zona) => aFila(deZona(zona), zona, zona)).sort((a, b) => a.barra - b.barra);
    return { referencia: aFila(deZona(""), "Toda la red", ""), filas, porAgencia: false };
  }
  const total = celda(datos, "avance", semana.Clave, estado.zona, "");
  const filas = datos.consultas.agencias
    .filter((agencia) => agencia.Clave === semana.Clave && agencia.Zona === estado.zona)
    .map((agencia) => ({
      nombre: agencia.CodigoAgencia,
      barra: conMeta ? agencia.AvanceMesPct : agencia.Monto,
      punto: conMeta ? agencia.AvanceSemanaPct : null,
      cifras: conMeta
        ? [porcentaje(agencia.AvanceMesPct), porcentaje(agencia.AvanceSemanaPct)]
        : [formatear(agencia.Monto, 1), ""],
      href: enlace(estado, { agencia: agencia.CodigoAgencia }, "p2"),
      esElegida: agencia.CodigoAgencia === estado.agencia,
    }))
    .sort((a, b) => a.barra - b.barra);
  const referencia = {
    nombre: `Toda ${estado.zona}`,
    barra: conMeta ? total.AvanceMesPct : total.Monto,
    punto: conMeta ? total.AvancePct : null,
    cifras: conMeta ? [porcentaje(total.AvanceMesPct), porcentaje(total.AvancePct)] : [formatear(total.Monto, 1), ""],
    href: "",
  };
  return { referencia, filas, porAgencia: true };
}

/**
 * La barra de una fila del ranking, con la línea de 100 % y el punto de la semana si lo hay.
 * @param {object} fila - fila del ranking.
 * @param {{escala: number, techo: number, alto: number, conMeta: boolean}} eje - escala del ranking.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la fila.
 */
function barraRanking(fila, eje, colores) {
  const grosor = Math.max(8, Math.min(24, eje.alto - 10));
  // Sin meta, la fila de referencia no lleva barra: su monto aplastaría las demás.
  const largo = fila.barra === null ? 0 : Math.min(fila.barra, eje.techo) * eje.escala;
  const centro = eje.alto / 2;
  const cien = eje.conMeta
    ? `<line x1="${100 * eje.escala}" y1="0" x2="${100 * eje.escala}" y2="${eje.alto}" stroke="${colores.tinta}" stroke-width="1.5"/>`
    : "";
  let punto = "";
  if (fila.punto !== null) {
    const x = Math.min(fila.punto, eje.techo) * eje.escala;
    // Un punto fuera del eje se dibuja en el borde como triángulo: la cifra exacta va en la columna.
    punto =
      fila.punto > eje.techo
        ? `<path d="M${x - 9} ${centro - 6}L${x} ${centro}L${x - 9} ${centro + 6}Z" fill="${colores.tinta}"/>`
        : `<circle cx="${x}" cy="${centro}" r="5.5" fill="${colores.tinta}" stroke="#FFFFFF" stroke-width="2"/>`;
  }
  return (
    `<svg width="${ANCHO_BARRAS_RANKING}" height="${eje.alto}" aria-hidden="true">` +
    `<rect x="0" y="${centro - grosor / 2}" width="${largo}" height="${grosor}" fill="${colores.principal}"/>${cien}${punto}</svg>`
  );
}

/**
 * El eje de arriba del ranking, con sus marcas de porcentaje.
 * @param {{escala: number, techo: number, conMeta: boolean}} eje - escala del ranking.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG del eje.
 */
function ejeRanking(eje, colores) {
  if (!eje.conMeta) {
    return `<svg width="${ANCHO_BARRAS_RANKING}" height="20" aria-hidden="true"></svg>`;
  }
  const marcas = [];
  for (let valor = 0; valor <= eje.techo; valor += 50) {
    const x = Math.min(valor * eje.escala, ANCHO_BARRAS_RANKING - 18);
    const peso = valor === 100 ? ' font-weight="600"' : "";
    marcas.push(
      `<text x="${x}" y="14" font-size="12"${peso} fill="${colores.tintaSuave}" text-anchor="${valor ? "middle" : "start"}">${valor} %</text>`,
    );
  }
  return `<svg width="${ANCHO_BARRAS_RANKING}" height="20" aria-hidden="true">${marcas.join("")}</svg>`;
}

/**
 * Una fila del ranking como enlace: a la zona en la página 1 o a la agencia en la página 2.
 * @param {object} fila - fila del ranking.
 * @param {object} eje - escala del ranking.
 * @param {string} clase - clase extra.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la fila.
 */
function filaRanking(fila, eje, clase, colores) {
  const contenido =
    `<span class="nombre-ranking">${escapar(fila.nombre)}</span>${barraRanking(fila, eje, colores)}` +
    fila.cifras.map((cifra) => `<span class="cifra-ranking">${cifra}</span>`).join("");
  const estilo = `style="height:${eje.alto}px"`;
  const elegida = fila.esElegida ? " elegida" : "";
  return fila.href
    ? `<a class="fila-ranking${elegida} ${clase}" href="${fila.href}" ${estilo}>${contenido}</a>`
    : `<div class="fila-ranking ${clase}" ${estilo}>${contenido}</div>`;
}

/**
 * Título, subtítulo y encabezados de columna del ranking según lo que muestra.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {boolean} porAgencia - si muestra agencias.
 * @returns {{titulo: string, sub: string, columnas: string[]}} los textos.
 */
function textosRanking(estado, semana, porAgencia) {
  const deProducto = estado.producto ? `, ${estado.producto}` : "";
  if (!semana.ConMeta) {
    const quien = porAgencia ? `agencias de ${estado.zona}` : "zonas";
    return {
      titulo: `Desembolsos de la semana por ${quien}`,
      sub: "2025 no tiene meta: el ranking ordena por el monto, de menor a mayor.",
      columnas: ["Real", ""],
    };
  }
  if (porAgencia) {
    const nota = estado.producto ? " Las agencias no bajan a producto: muestran todos." : "";
    return {
      titulo: `Avance contra meta de las agencias de ${estado.zona}`,
      sub: `Barra: mes a la fecha, de menor a mayor. Punto: la semana. Clic en una agencia para ver sus ejecutivos.${nota}`,
      columnas: ["Mes", "Semana"],
    };
  }
  return {
    titulo: `Avance de la semana contra meta por zona${deProducto}`,
    sub: "De menor a mayor; la línea marca el 100 %. Clic en una zona para ver sus agencias.",
    columnas: ["Semana", "Mes"],
  };
}

/**
 * El panel del ranking.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{marcado: string, peor: object}} el panel y la fila más atrás.
 */
function dibujarRanking(datos, estado, semana, colores) {
  const { referencia, filas, porAgencia } = filasRanking(datos, estado, semana);
  if (!semana.ConMeta) {
    referencia.barra = null;
  }
  const maximo = Math.max(...filas.map((fila) => fila.barra), referencia.barra ?? 0);
  const techo = semana.ConMeta ? Math.min(TECHO_RANKING, Math.max(120, Math.ceil(maximo / 20) * 20)) : maximo * 1.05;
  const alto = Math.min(ALTO_MAXIMO_FILA, Math.floor(ALTO_UTIL_RANKING / (filas.length + 1)));
  const eje = { escala: ANCHO_BARRAS_RANKING / techo, techo, alto, conMeta: semana.ConMeta };
  const { titulo, sub, columnas } = textosRanking(estado, semana, porAgencia);
  const encabezado =
    `<div class="fila-ranking encabezado"><span class="nombre-ranking"></span>${ejeRanking(eje, colores)}` +
    columnas.map((columna) => `<span class="cifra-ranking">${columna}</span>`).join("") +
    "</div>";
  const contenido =
    `<p class="titulo-panel">${escapar(titulo)}</p><p class="sub-panel">${escapar(sub)}</p>` +
    `<div class="ranking">${encabezado}${filaRanking(referencia, eje, "referencia", colores)}` +
    filas.map((fila) => filaRanking(fila, eje, "", colores)).join("") +
    "</div>";
  return { marcado: caja(PANEL_RANKING, contenido, "panel"), peor: filas[0] };
}

// Embudo de la cohorte

/**
 * Una tasa del embudo (K4 o K5) contra la del año anterior, o atenuada si la cohorte no maduró.
 * @param {string} nombre - nombre de la tasa.
 * @param {number|null} tasa - la tasa de la cohorte.
 * @param {number|null} previa - la del año anterior.
 * @param {{esMadura: boolean, conPy: boolean}} lectura - si se compara.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la tasa.
 */
function tasaEmbudo(nombre, tasa, previa, lectura, colores) {
  const valor = tasa === null ? "Sin casos" : porcentaje(tasa);
  let comparacion = "";
  if (lectura.esMadura && lectura.conPy && tasa !== null && previa !== null) {
    const delta = tasa - previa;
    comparacion = `<p class="linea-tasa">Año anterior ${porcentaje(previa)}, <span class="fuerte" style="color:${colorVarianza(delta, colores)}">${conSigno(delta, 1)} pp</span></p>`;
  }
  return (
    `<div class="tasa"><p class="etiqueta">${escapar(nombre)}</p>` +
    `<p class="valor-medio${lectura.esMadura ? "" : " atenuado"}">${valor}</p>${comparacion}</div>`
  );
}

/**
 * El panel del embudo de la cohorte de ingreso de la semana.
 * @param {object} semana - la semana elegida.
 * @param {object} solicitud - fila de solicitudes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarEmbudo(semana, solicitud, colores) {
  const { decididaPct, esMadura } = madurez(solicitud);
  const etapas = [
    ["Ingresadas", solicitud.Ingresadas, ""],
    ["Decididas", solicitud.Decididas, `${formatear(decididaPct, 0)} %`],
    ["Aprobadas", solicitud.Aprobadas, ""],
    ["Desembolsadas", solicitud.Desembolsadas, ""],
  ];
  const escala = ANCHO_BARRAS_EMBUDO / Math.max(solicitud.Ingresadas, 1);
  const filas = etapas
    .map(
      ([nombre, valor, nota]) =>
        `<div class="fila-embudo"><span class="nombre-embudo">${nombre}</span>` +
        `<svg width="${ANCHO_BARRAS_EMBUDO}" height="26" aria-hidden="true"><rect x="0" y="3" width="${Math.max(1, valor * escala)}" height="20" fill="${colores.principal}"/></svg>` +
        `<span class="cifra-embudo">${formatear(valor, 0)}</span><span class="nota-embudo">${nota}</span></div>`,
    )
    .join("");
  const lectura = { esMadura, conPy: semana.ConPy };
  const madura = esMadura
    ? `<p class="linea-tasa suave">${formatear(decididaPct, 0)} % decidida${semana.ConPy ? ": la cohorte ya se compara" : ""}.</p>`
    : `<p class="linea-tasa">${avisoMadurez(decididaPct)}</p><p class="linea-tasa suave">Sin ΔPY hasta ${UMBRAL_MADUREZ} % decidida.</p>`;
  const tasas =
    tasaEmbudo(
      "Aprobación: aprobadas sobre decididas",
      solicitud.AprobacionPct,
      solicitud.AprobacionPyPct,
      lectura,
      colores,
    ) +
    tasaEmbudo(
      "Conversión: desembolsadas sobre aprobadas resueltas",
      solicitud.ConversionPct,
      solicitud.ConversionPyPct,
      lectura,
      colores,
    ) +
    madura;
  const contenido =
    `<p class="titulo-panel">Embudo de la cohorte de la ${nombreSemana(semana)}</p>` +
    `<p class="sub-panel">Solicitudes que ingresaron en la semana, con su estado al corte del ${FECHA_CORTE}.</p>` +
    `<div class="embudo"><div class="etapas">${filas}</div><div class="tasas">${tasas}</div></div>`;
  return caja(PANEL_EMBUDO, contenido, "panel");
}

// Avance por producto

/**
 * Las marcas de un producto: meta en contorno, real sólido (rayado en curso) y año anterior como línea.
 * @param {object} fila - fila de avance del producto.
 * @param {object} semana - la semana elegida.
 * @param {number} escala - píxeles por millón.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG de la fila.
 */
function barrasProducto(fila, semana, escala, colores) {
  const meta = semana.ConMeta
    ? `<rect x="0.75" y="4.75" width="${fila.MetaCorte * escala}" height="26.5" fill="none" stroke="${colores.tinta}" stroke-width="1.5"/>`
    : "";
  const relleno = semana.EnCurso ? "url(#rayaProducto)" : colores.principal;
  const previo = semana.ConPy
    ? `<line x1="${fila.MontoPy * escala}" y1="0" x2="${fila.MontoPy * escala}" y2="36" stroke="${colores.serieSecundaria}" stroke-width="3"/>`
    : "";
  return (
    `<svg width="${ANCHO_BARRAS_PRODUCTO}" height="36" aria-hidden="true">${patronRayado("rayaProducto", colores.principal)}${meta}` +
    `<rect x="0" y="11" width="${fila.Monto * escala}" height="14" fill="${relleno}" stroke="${colores.principal}"/>${previo}</svg>`
  );
}

/**
 * El panel del avance de la semana por producto.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarProductos(datos, estado, semana, colores) {
  const filas = PRODUCTOS.map((producto) => ({
    producto,
    fila: celda(datos, "avance", semana.Clave, estado.zona, producto),
  }));
  const maximo = Math.max(...filas.map(({ fila }) => Math.max(fila.Monto, fila.MetaCorte ?? 0, fila.MontoPy ?? 0)));
  const escala = (ANCHO_BARRAS_PRODUCTO - 4) / maximo;
  const cuerpo = filas
    .map(({ producto, fila }) => {
      const atenuada = estado.producto && estado.producto !== producto ? " atenuada" : "";
      const avance = semana.ConMeta ? porcentaje(fila.AvancePct) : "";
      const delta = fila.VariacionPyPct;
      const varianza = semana.ConPy
        ? `<span class="fuerte" style="color:${colorVarianza(delta, colores)}">${conSigno(delta, 1)} %</span>`
        : "";
      return (
        `<div class="fila-producto${atenuada}"><span class="nombre-producto">${producto}</span>${barrasProducto(fila, semana, escala, colores)}` +
        `<span class="cifra-producto">${formatear(fila.Monto, 1)}</span><span class="cifra-producto fuerte">${avance}</span>` +
        `<span class="cifra-producto">${varianza}</span></div>`
      );
    })
    .join("");
  const meta = semana.EnCurso ? "meta a la fecha en contorno" : "meta en contorno";
  const sub = semana.ConMeta
    ? `Millones de soles. Real sólido, ${meta}; la línea es el año anterior.`
    : "Millones de soles. 2025 no tiene meta ni año anterior en el reporte.";
  const encabezado =
    '<div class="fila-producto encabezado"><span class="nombre-producto"></span><span class="hueco-barras"></span>' +
    '<span class="cifra-producto">Real</span><span class="cifra-producto">Avance</span><span class="cifra-producto">ΔPY</span></div>';
  const lugar = estado.zona ? `, ${estado.zona}` : "";
  const contenido =
    `<p class="titulo-panel">Avance de la semana por producto${escapar(lugar)}</p><p class="sub-panel">${sub}</p>` +
    `<div class="productos">${encabezado}${cuerpo}</div>`;
  return caja(PANEL_PRODUCTO, contenido, "panel");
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
 * Titular de hallazgo de la página 1, con cada cifra de la semana elegida.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - fila de avance de los filtros.
 * @param {object} estado - estado de la URL.
 * @param {object} peor - la fila más atrás del ranking.
 * @returns {string} el titular.
 */
export function armarTitularMetas(semana, avance, estado, peor) {
  const nombre = nombreSemana(semana);
  const sujeto = sujetoTitular(estado);
  if (!semana.ConMeta) {
    return `${sujeto} desembolsó ${formatear(avance.Monto, 1)} M en la ${nombre}; 2025 no tiene meta`;
  }
  if (semana.EnCurso) {
    const quien = sujeto === "La red" ? `La ${nombre}` : `${sujeto}, en la ${nombre},`;
    return `${quien} va en ${porcentaje(avance.AvancePct)} de su meta a la fecha, con ${semana.HabilesCorte} de ${semana.Habiles} días hábiles`;
  }
  const inicio = `${sujeto} cerró la ${nombre} en ${porcentaje(avance.AvancePct)} de su meta`;
  if (estado.zona) {
    return `${inicio}; ${peor.nombre} es la agencia más atrás en el mes, con ${peor.cifras[0]}`;
  }
  return `${inicio}; ${peor.nombre} quedó en ${peor.cifras[0]}`;
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarMetas(datos, estado, colores) {
  const semana = leerSemana(datos, estado.semana);
  const avance = celda(datos, "avance", semana.Clave, estado.zona, estado.producto);
  const solicitud = celda(datos, "solicitudes", semana.Clave, estado.zona, estado.producto);
  const ranking = dibujarRanking(datos, estado, semana, colores);
  return {
    titular: armarTitularMetas(semana, avance, estado, ranking.peor),
    contenido:
      dibujarTarjetas({ semana, avance, solicitud, colores }) +
      ranking.marcado +
      dibujarEmbudo(semana, solicitud, colores) +
      dibujarProductos(datos, estado, semana, colores),
  };
}
