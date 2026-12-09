// Propósito : dibuja la página 1, turno en curso (dirección O2, muro de sala): tres cifras grandes, la barra del turno
//             y la lista «Qué hacer ahora», para leer a 4 m si la mina va al ritmo del plan.
// Entradas  : datos.json (turno, cortes, flota y acciones), los colores de los tokens y la fila del corte elegido.
// Salidas   : el titular de hallazgo y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  conSigno,
  escapar,
  filas,
  formatear,
  formatearMinutos,
  leyendaPrioridad,
  marcaPrioridad,
} from "./comun.js";

// Columnas de 3 de zonas.json; el contenido empieza en y 156, bajo la franja del titular.
const COLUMNAS = [48, 664, 1280];
const TARJETA = { y: 156, w: 592, h: 232 };
const BARRA = { x: 48, y: 412, w: 1824, h: 132 };
const PISTA = { y: 40, alto: 48 };
const LISTA = { x: 48, y: 568, w: 1824, h: 464 };
const ALTO_FILA_ACCION = 68;
const SEPARACION_FILAS = 8;
const LADO_MARCA = 32;
const ANCHO_ROTULO_PLAN = 260;
// Ancho mínimo de la barra real para que su rótulo quepa adentro; si no, va a su derecha.
const ANCHO_ROTULO_REAL = 220;
// Nombre corto de cada causa fuera de producción, para que el desglose entre en una línea a 4 m.
const CAUSAS_CORTAS = {
  "Cola en pala": "en cola",
  "Cola en destino": "en cola de descarga",
  "Detenido sin causa": "detenido",
  Voladura: "en voladura",
  Refrigerio: "en refrigerio",
  Falla: "en falla",
  "Mantenimiento programado": "en mantenimiento",
};
// Caracteres que entran en la línea del desglose a 30 px; las causas que no entran pasan a la nota.
const LARGO_LINEA_CAUSAS = 32;

/**
 * Marcado de una tarjeta grande.
 * @param {number} columna - índice de la columna, de 0 a 2.
 * @param {{etiqueta: string, cifra: string, unidad: string, linea: string, colorLinea: string, nota: string,
 *   borde: string}} tarjeta - textos y colores.
 * @returns {string} la tarjeta posicionada.
 */
function tarjetaGrande(columna, tarjeta) {
  const contenido =
    `<p class="etiqueta-grande">${escapar(tarjeta.etiqueta)}</p>` +
    `<p class="cifra-grande">${tarjeta.cifra}<span class="unidad-grande"> ${escapar(tarjeta.unidad)}</span></p>` +
    `<p class="linea-grande" style="color:${tarjeta.colorLinea}">${escapar(tarjeta.linea)}</p>` +
    `<p class="nota-grande">${escapar(tarjeta.nota)}</p>`;
  return caja(
    { x: COLUMNAS[columna], y: TARJETA.y, w: TARJETA.w, h: TARJETA.h },
    contenido,
    "panel tarjeta-grande",
    `border-color:${tarjeta.borde}`,
  );
}

/**
 * Tarjeta de K1 a K3: toneladas al corte y su desvío contra el plan al corte.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la tarjeta.
 */
function tarjetaToneladas(corte, colores) {
  const bajoPlan = corte.DesvioT < 0;
  return tarjetaGrande(0, {
    etiqueta: "Toneladas al corte",
    cifra: formatear(corte.RealCorteT, 0),
    unidad: "t",
    linea: `${conSigno(corte.DesvioT, 0)} t, ${conSigno(corte.DesvioPct, 1)} %`,
    colorLinea: bajoPlan ? colores.aviso : colores.bien,
    nota: `contra el plan al corte, ${formatear(corte.PlanCorteT, 0)} t`,
    borde: bajoPlan ? colores.aviso : colores.borde,
  });
}

/**
 * Tarjeta de K4: ritmo requerido contra la mejor hora cerrada; con el turno cerrado, la mejor hora.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la tarjeta.
 */
function tarjetaRitmo(corte, colores) {
  const mejorHora = `de ${corte.MejorHoraInicio} a ${corte.MejorHoraFin}`;
  if (corte.HorasRestantes === 0) {
    return tarjetaGrande(1, {
      etiqueta: "Mejor hora del turno",
      cifra: formatear(corte.MejorHoraT, 0),
      unidad: "t",
      linea: mejorHora,
      colorLinea: colores.bien,
      nota: "Turno cerrado: no quedan horas por cubrir",
      borde: colores.borde,
    });
  }
  const faltan = corte.PlanTurnoT - corte.RealCorteT;
  const ritmo = Math.max(corte.RitmoRequeridoTph, 0);
  const masQueLaMejor = ritmo > corte.MejorHoraT;
  return tarjetaGrande(1, {
    etiqueta: "Ritmo para cerrar en plan",
    cifra: formatear(ritmo, 0),
    unidad: "t/h",
    linea: `la mejor hora fue ${formatear(corte.MejorHoraT, 0)} t`,
    colorLinea: masQueLaMejor ? colores.aviso : colores.bien,
    nota:
      faltan > 0
        ? `${mejorHora}; faltan ${formatear(faltan, 0)} t en ${corte.HorasRestantes} h`
        : `${mejorHora}; el plan del turno ya se cumplió`,
    borde: masQueLaMejor ? colores.aviso : colores.borde,
  });
}

/**
 * Tarjeta de K5: camiones en Tiempo Productivo al corte y el desglose de los demás por causa.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la tarjeta.
 */
function tarjetaCamiones(datos, corte, colores) {
  const flota = filas(datos, "flota", "IdHora", corte.IdHora);
  const productivos = flota
    .filter((grupo) => grupo.Categoria === "Productivo")
    .reduce((suma, grupo) => suma + grupo.Camiones, 0);
  const fuera = flota
    .filter((grupo) => grupo.Categoria !== "Productivo")
    .sort((a, b) => b.Camiones - a.Camiones || a.Causa.localeCompare(b.Causa))
    .map((grupo) => `${grupo.Camiones} ${CAUSAS_CORTAS[grupo.Causa] ?? grupo.Causa.toLowerCase()}`);
  // La línea toma causas en orden mientras entren; el resto va a la nota, para no salirse de la tarjeta.
  const enLinea = [];
  for (const causa of fuera) {
    if (enLinea.length === 0 || [...enLinea, causa].join(", ").length <= LARGO_LINEA_CAUSAS) {
      enLinea.push(causa);
    } else {
      break;
    }
  }
  const resto = fuera.slice(enLinea.length);
  return tarjetaGrande(2, {
    etiqueta: "Camiones produciendo",
    cifra: formatear(productivos, 0),
    unidad: `de ${datos.consultas.turno[0].Camiones}`,
    linea: fuera.length ? enLinea.join(", ") : "toda la flota en ciclo",
    colorLinea: colores.tinta,
    nota: resto.length ? resto.join(", ") : "en carga, acarreo, descarga o retorno al corte",
    borde: colores.borde,
  });
}

/**
 * Barra del turno: real acumulado, marca del plan al corte y plan del turno, en una escala de toneladas.
 * @param {object} corte - fila de cortes.
 * @param {string} horaFin - hora de fin del turno.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function barraTurno(corte, horaFin, colores) {
  // La escala llega al plan del turno o al real, el que sea mayor: un turno sobre el plan no se sale de la pista.
  const tope = Math.max(corte.PlanTurnoT, corte.RealCorteT);
  const x = (toneladas) => (toneladas / tope) * BARRA.w;
  const anchoReal = x(corte.RealCorteT);
  const xPlanCorte = x(corte.PlanCorteT);
  const esFinDeTurno = corte.PlanCorteT === corte.PlanTurnoT;
  const rotuloReal = `${formatear(corte.RealCorteT, 0)} t real`;
  const rotuloRealAdentro = anchoReal >= ANCHO_ROTULO_REAL;
  // Si la marca del plan cae cerca del final de la barra real, el rótulo termina antes de la marca.
  const finRotuloReal =
    xPlanCorte < anchoReal && anchoReal - xPlanCorte < ANCHO_ROTULO_REAL ? xPlanCorte - 14 : anchoReal - 16;
  const xRotuloPlan = Math.min(Math.max(xPlanCorte - ANCHO_ROTULO_PLAN / 2, 0), BARRA.w - ANCHO_ROTULO_PLAN);
  const marcaPlanTurno =
    tope > corte.PlanTurnoT
      ? `<div class="abs" style="left:${x(corte.PlanTurnoT) - 1}px;top:${PISTA.y - 8}px;width:2px;height:${PISTA.alto + 16}px;background:${colores.tinta}"></div>`
      : "";
  const contenido =
    `<p class="abs titulo-barra">Toneladas acumuladas del turno contra el plan</p>` +
    `<p class="abs plan-turno">Plan del turno: <b>${formatear(corte.PlanTurnoT, 0)} t</b> a las ${horaFin}</p>` +
    `<div class="abs" style="left:0;top:${PISTA.y}px;width:${BARRA.w}px;height:${PISTA.alto}px;background:${colores.panel}"></div>` +
    `<div class="abs" style="left:0;top:${PISTA.y}px;width:${anchoReal}px;height:${PISTA.alto}px;background:${colores.principal}"></div>` +
    marcaPlanTurno +
    `<div class="abs" style="left:${xPlanCorte - 2}px;top:${PISTA.y - 10}px;width:4px;height:${PISTA.alto + 20}px;background:${colores.serieSecundaria}"></div>` +
    (rotuloRealAdentro
      ? `<p class="abs rotulo-real" style="left:0;width:${finRotuloReal}px;color:${colores.lienzo}">${rotuloReal}</p>`
      : `<p class="abs rotulo-real" style="left:${Math.max(anchoReal, xPlanCorte + 2) + 12}px;text-align:left">${rotuloReal}</p>`) +
    `<p class="abs rotulo-plan" style="left:${xRotuloPlan}px;width:${ANCHO_ROTULO_PLAN}px">` +
    `${esFinDeTurno ? "Plan del turno" : "Plan al corte"} <b>${formatear(corte.PlanCorteT, 0)} t</b></p>`;
  return caja(BARRA, contenido, "barra-turno");
}

/**
 * Qué pasa con el equipo, en palabras, según la regla que se cumple.
 * @param {object} accion - fila de acciones.
 * @returns {string} la frase.
 */
function quePasa(accion) {
  const frases = {
    A1: () => `Detenido sin causa hace ${formatearMinutos(accion.Minutos)} min, en ${accion.Lugar}`,
    A2: () => `${accion.Camiones} camiones en cola; el que más espera lleva ${formatearMinutos(accion.Minutos)} min`,
    A3: () =>
      `Acarreo cargado ${formatear(accion.DesvioAcarreoPct, 1)} % más lento que el estándar de ${accion.Rampa} ` +
      `(${formatearMinutos(accion.AcarreoEstandarMin)} min)`,
    A4: () => `${accion.Estado} hasta las ${accion.HoraFinPrevisto}: faltan ${formatearMinutos(accion.Minutos)} min`,
  };
  return frases[accion.CodigoRegla]();
}

/**
 * Lista «Qué hacer ahora», por prioridad; vacía, lo dice.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function listaAcciones(datos, corte, colores) {
  const acciones = filas(datos, "acciones", "IdHora", corte.IdHora).sort(
    (a, b) => a.Prioridad - b.Prioridad || a.CodigoRegla.localeCompare(b.CodigoRegla),
  );
  const cabeza = `<div class="cabeza-lista"><p>Qué hacer ahora, por prioridad</p>${leyendaPrioridad(20, colores)}</div>`;
  const cuerpo = acciones.length
    ? acciones
        .map(
          (accion) =>
            `<div class="fila-accion" style="height:${ALTO_FILA_ACCION}px;margin-bottom:${SEPARACION_FILAS}px">` +
            `${marcaPrioridad(accion.Prioridad, LADO_MARCA, colores)}` +
            `<span class="equipo-accion">${escapar(accion.CodigoEquipo)}</span>` +
            `<span class="que-pasa">${escapar(quePasa(accion))}</span>` +
            `<span class="accion-sugerida">${escapar(accion.Accion)}</span></div>`,
        )
        .join("")
    : `<div class="fila-accion vacia" style="height:${ALTO_FILA_ACCION}px">` +
      `Ningún equipo cumple una regla de acción a las ${corte.HoraCorte}. Las reglas están en «¿Cómo leer?».</div>`;
  return caja(LISTA, cabeza + cuerpo, "lista-acciones");
}

/**
 * Titular de hallazgo de la página 1, con las cifras del corte.
 * @param {object} corte - fila de cortes.
 * @returns {string} el titular.
 */
function titularTurno(corte) {
  const desvio = formatear(Math.abs(corte.DesvioT), 0);
  const lado = corte.DesvioT < 0 ? "bajo" : "sobre";
  if (corte.HorasRestantes === 0) {
    return `El turno cerró con ${formatear(corte.RealCorteT, 0)} t: ${desvio} t ${lado} el plan (${conSigno(corte.DesvioPct, 1)} %)`;
  }
  const ritmo = formatear(Math.max(corte.RitmoRequeridoTph, 0), 0);
  return corte.DesvioT < 0
    ? `${desvio} t bajo el plan a las ${corte.HoraCorte}; hace falta ir a ${ritmo} t/h para cerrar en plan`
    : `${desvio} t sobre el plan a las ${corte.HoraCorte}; basta con ${ritmo} t/h para cerrar en plan`;
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @param {object} corte - fila de cortes del corte elegido.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarTurno(datos, colores, corte) {
  return {
    titular: titularTurno(corte),
    contenido:
      tarjetaToneladas(corte, colores) +
      tarjetaRitmo(corte, colores) +
      tarjetaCamiones(datos, corte, colores) +
      barraTurno(corte, datos.consultas.turno[0].HoraFin, colores) +
      listaAcciones(datos, corte, colores),
  };
}
