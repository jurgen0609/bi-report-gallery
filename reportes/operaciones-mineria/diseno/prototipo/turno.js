// Propósito : dibuja la página 1, turno en curso, para leerla a 4 m: toneladas, avance y ritmo; la variación por pala
//             en una cascada horizontal con los camiones de cada frente; y los avisos con las toneladas de cada equipo.
// Entradas  : datos.json (turno, cortes, equipos, flota y acciones), los colores de los tokens y la fila del corte.
// Salidas   : el titular y el marcado del contenido, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  conSigno,
  conSignoCifra,
  escapar,
  filas,
  formatear,
  formatearCifra,
  formatearMinutos,
  iconoCamion,
  leyendaPrioridad,
  marcaPrioridad,
} from "./comun.js";

// El bloque protagonista reúne las tres cifras que se leen primero; los demás paneles van en el fondo común.
const PROTAGONISTA = { x: 136, y: 128, w: 1736, h: 200 };
const TONELADAS = { x: 160, y: 128, w: 404, h: 200 };
const AVANCE = { x: 612, y: 128, w: 808, h: 200 };
const RITMO = { x: 1468, y: 128, w: 392, h: 200 };
const FILETES = [452, 1308];
const PALAS = { x: 136, y: 344, w: 1736, h: 356 };
const AVISOS = { x: 136, y: 716, w: 1128, h: 316 };
const CAMIONES = { x: 1280, y: 716, w: 592, h: 316 };
const PISTA = { y: 92, alto: 44 };
const ALTO_FILA_PALA = 62;
const Y_FILAS_PALA = 70;
const CASCADA = { x: 452, w: 620, alto: 36, margen: 24 };
const ANCHO_ROTULO = 220;
const LADO_MARCA = 34;
const ALTO_FILA_AVISO = 62;
const LADO_CAMION = 40;
const ANCHO_MINIMO_PASO = 3;
// Nombre corto de cada causa fuera de producción, para leer el desglose a distancia.
const CAUSAS_CORTAS = {
  "Cola en pala": "en cola",
  "Cola en destino": "en cola de descarga",
  "Detenido sin causa": "detenido",
  Voladura: "en voladura",
  Refrigerio: "en refrigerio",
  Falla: "en falla",
  "Mantenimiento programado": "en mantenimiento",
};

/**
 * Las palas del corte, de la que más pierde a la que más gana, con sus camiones en el frente.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @returns {object[]} las filas de equipos de las palas, con «enFrente».
 */
function ordenarPalas(datos, corte) {
  const equipos = filas(datos, "equipos", "IdHora", corte.IdHora);
  return equipos
    .filter((equipo) => equipo.Tipo === "Pala")
    .map((pala) => ({
      ...pala,
      enFrente: equipos.filter((equipo) => equipo.Tipo !== "Pala" && equipo.Lugar === `Frente ${pala.CodigoEquipo}`)
        .length,
    }))
    .sort((a, b) => a.DesvioT - b.DesvioT || a.CodigoEquipo.localeCompare(b.CodigoEquipo));
}

/**
 * Bloque de una cifra grande con sus notas.
 * @param {object} zona - posición y tamaño.
 * @param {{clase: string, titulo: string, cifra: string, unidad: string, notas: string[]}} bloque - sus textos.
 * @returns {string} el bloque posicionado.
 */
function bloqueCifra(zona, { clase, titulo, cifra, unidad, notas }) {
  return caja(
    zona,
    `<h2>${escapar(titulo)}</h2><p class="cifra-grande">${cifra}<span class="unidad-grande">${escapar(unidad)}</span></p>` +
      notas.map((nota) => `<p class="nota-grande">${escapar(nota)}</p>`).join(""),
    `bloque-${clase}`,
  );
}

/**
 * Ritmo que hace falta para cerrar en plan; con el turno cerrado, la mejor hora.
 * @param {object} corte - fila de cortes.
 * @returns {string} el bloque.
 */
function bloqueRitmo(corte) {
  const tramo = `de ${corte.MejorHoraInicio} a ${corte.MejorHoraFin}`;
  const mejor = formatear(corte.MejorHoraT, 0);
  if (corte.HorasRestantes === 0) {
    return bloqueCifra(RITMO, {
      clase: "ritmo",
      titulo: "Mejor hora",
      cifra: mejor,
      unidad: "t",
      notas: [tramo, "Turno cerrado"],
    });
  }
  return bloqueCifra(RITMO, {
    clase: "ritmo",
    titulo: "Ritmo requerido",
    cifra: formatear(Math.max(corte.RitmoRequeridoTph, 0), 0),
    unidad: "t/h",
    notas: [
      `Mejor hora: ${mejor} t, ${tramo}`,
      `Faltan ${formatear(corte.PlanTurnoT - corte.RealCorteT, 0)} t en ${corte.HorasRestantes} h`,
    ],
  });
}

/**
 * Barra del turno: el real, el tramo que lo separa del plan al corte con su corchete, y el plan del turno.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function bloqueAvance(corte, colores) {
  // La escala llega al plan del turno o al real, el que sea mayor: un turno sobre el plan no se sale de la pista.
  const tope = Math.max(corte.PlanTurnoT, corte.RealCorteT);
  const x = (toneladas) => (toneladas / tope) * AVANCE.w;
  const [desde, hasta] = [corte.RealCorteT, corte.PlanCorteT].sort((a, b) => a - b).map(x);
  const faltan = corte.DesvioT < 0;
  const medio = Math.min(Math.max((desde + hasta) / 2, ANCHO_ROTULO / 2), AVANCE.w - ANCHO_ROTULO / 2);
  const esCierre = corte.PlanCorteT === corte.PlanTurnoT;
  const base = PISTA.y + PISTA.alto;
  const rotuloPlan = (texto, valor, estilo) =>
    `<p class="abs rotulo-plan" style="top:${base + 14}px;${estilo}">${texto} <b>${formatear(valor, 0)}</b></p>`;
  const xPlan = Math.max(x(corte.PlanCorteT) - ANCHO_ROTULO / 2, 0);
  // Cerca del final, el rótulo del plan al corte termina antes de que empiece el del plan del turno.
  const xPlanCorte = Math.min(xPlan, AVANCE.w - 2 * ANCHO_ROTULO - 16);
  const svg =
    `<svg class="abs" style="left:0;top:0" width="${AVANCE.w}" height="${AVANCE.h}" aria-hidden="true">` +
    `<defs><pattern id="falta" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">` +
    `<rect width="8" height="8" fill="${colores.accionSuave}"/><rect width="4" height="8" fill="${colores.principal}"/>` +
    `</pattern></defs>` +
    `<rect y="${PISTA.y}" width="${AVANCE.w}" height="${PISTA.alto}" fill="${colores.lienzo}"/>` +
    `<rect y="${PISTA.y}" width="${x(corte.RealCorteT)}" height="${PISTA.alto}" fill="${colores.contexto}"/>` +
    `<rect x="${desde}" y="${PISTA.y}" width="${Math.max(hasta - desde, ANCHO_MINIMO_PASO)}" height="${PISTA.alto}" ` +
    `fill="${faltan ? "url(#falta)" : colores.tintaSuave}"/>` +
    `<path d="M${desde} ${PISTA.y - 4}v-10H${hasta}v10" fill="none" stroke="${colores.tinta}" stroke-width="2"/>` +
    `<line x1="${x(corte.PlanCorteT)}" x2="${x(corte.PlanCorteT)}" y1="${PISTA.y - 4}" y2="${base + 10}" ` +
    `stroke="${colores.tinta}" stroke-width="3"/></svg>`;
  return caja(
    AVANCE,
    `<h2>Avance vs plan</h2>${svg}` +
      `<p class="abs rotulo-desvio ${faltan ? "falta" : ""}" style="left:${medio - ANCHO_ROTULO / 2}px;width:${ANCHO_ROTULO}px">` +
      `${conSigno(corte.DesvioT, 0)} t</p>` +
      (esCierre ? "" : rotuloPlan("Plan al corte", corte.PlanCorteT, `left:${xPlanCorte}px;width:${ANCHO_ROTULO}px`)) +
      rotuloPlan("Plan del turno", corte.PlanTurnoT, `right:0;text-align:right`),
    "bloque-avance",
  );
}

/**
 * La cascada horizontal: cada pala lleva el plan un paso más cerca del real, en la fila de esa pala.
 * @param {object[]} palas - las palas, en orden.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el SVG y los rótulos del plan y del real.
 */
function cascada(palas, corte, colores) {
  const niveles = [corte.PlanCorteT];
  for (const pala of palas) {
    niveles.push(niveles[niveles.length - 1] + pala.DesvioT);
  }
  const [minimo, maximo] = [Math.min(...niveles), Math.max(...niveles)];
  const util = CASCADA.w - 2 * CASCADA.margen;
  const x = (nivel) => CASCADA.margen + ((nivel - minimo) / Math.max(maximo - minimo, 1)) * util;
  const alto = palas.length * ALTO_FILA_PALA;
  const pasos = palas
    .map((pala, indice) => {
      const [antes, despues] = [x(niveles[indice]), x(niveles[indice + 1])];
      const y = indice * ALTO_FILA_PALA + (ALTO_FILA_PALA - CASCADA.alto) / 2;
      const esFoco = indice === 0 && pala.DesvioT < 0;
      const color = esFoco ? colores.principal : pala.DesvioT < 0 ? colores.contexto : colores.tintaSuave;
      const ancho = Math.max(Math.abs(despues - antes), ANCHO_MINIMO_PASO);
      return (
        `<rect x="${Math.min(antes, despues)}" y="${y}" width="${ancho}" height="${CASCADA.alto}" fill="${color}"/>` +
        `<line x1="${despues}" x2="${despues}" y1="${y + CASCADA.alto}" ` +
        `y2="${indice === palas.length - 1 ? alto : y + ALTO_FILA_PALA}" stroke="${colores.tintaSuave}" stroke-dasharray="3 3"/>`
      );
    })
    .join("");
  const entrada = (ALTO_FILA_PALA - CASCADA.alto) / 2;
  const rotulo = (texto, valor, nivel, top) => {
    const izquierda = Math.min(Math.max(x(nivel) - ANCHO_ROTULO / 2, 0), CASCADA.w - ANCHO_ROTULO);
    return (
      `<p class="abs rotulo-plan" style="left:${CASCADA.x + izquierda}px;top:${top}px;width:${ANCHO_ROTULO}px">` +
      `${texto} <b>${formatear(valor, 0)}</b></p>`
    );
  };
  return (
    `<svg class="abs" style="left:${CASCADA.x}px;top:${Y_FILAS_PALA}px" width="${CASCADA.w}" height="${alto}" role="img" ` +
    `aria-label="Del plan al real, un paso por pala"><line x1="${x(niveles[0])}" x2="${x(niveles[0])}" y1="0" y2="${entrada}" ` +
    `stroke="${colores.tintaSuave}" stroke-dasharray="3 3"/>${pasos}</svg>` +
    rotulo("Plan", corte.PlanCorteT, niveles[0], Y_FILAS_PALA - 28) +
    rotulo("Real", corte.RealCorteT, niveles[niveles.length - 1], Y_FILAS_PALA + alto + 2)
  );
}

/**
 * Variación por pala: estado, paso de la cascada, toneladas y un ícono por camión en su frente.
 * @param {object[]} palas - las palas, en orden.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function bloquePalas(palas, corte, colores) {
  const cuerpo = palas
    .map((pala, indice) =>
      caja(
        { x: 0, y: Y_FILAS_PALA + indice * ALTO_FILA_PALA, w: PALAS.w, h: ALTO_FILA_PALA },
        `<b class="codigo">${escapar(pala.CodigoEquipo)}</b><span class="estado-pala">${escapar(pala.Estado)}</span>` +
          `<b class="toneladas-pala">${conSigno(pala.DesvioT, 0)} t</b><span class="camiones-pala">` +
          `${iconoCamion(LADO_CAMION, colores.tinta).repeat(pala.enFrente)}</span>`,
        `fila-pala ${indice === 0 && pala.DesvioT < 0 ? "foco" : ""}`,
      ),
    )
    .join("");
  return caja(
    PALAS,
    `<h2>Variación por pala vs plan</h2><p class="sub abs sub-palas" data-prosa>Cada ícono es un camión en el frente de la pala.</p>` +
      cuerpo +
      cascada(palas, corte, colores),
    "panel bloque-palas",
  );
}

/**
 * Qué pasa con el equipo, en palabras, según la regla que se cumple.
 * @param {object} accion - fila de acciones.
 * @returns {string} la frase.
 */
function quePasa(accion) {
  const minutos = formatearMinutos(accion.Minutos ?? 0);
  const frases = {
    A1: () => `Detenido sin causa hace ${minutos} min, en ${accion.Lugar}`,
    A2: () => `${accion.Camiones} camiones en cola, y el que más espera lleva ${minutos} min`,
    A3: () =>
      `Viaje cargado ${formatearCifra(accion.DesvioAcarreoPct)} % más lento que los ` +
      `${formatearMinutos(accion.AcarreoEstandarMin)} min estándar de ${accion.Rampa}`,
    A4: () => `${accion.Estado} hasta las ${accion.HoraFinPrevisto}, faltan ${minutos} min`,
  };
  return frases[accion.CodigoRegla]();
}

/**
 * El bloque cuando ningún equipo cumple una regla: lo dice y nombra la pala que más pierde.
 * @param {object[]} palas - las palas, en orden.
 * @param {object} corte - fila de cortes.
 * @returns {string} el marcado.
 */
function sinAvisos([pala], corte) {
  const detalle =
    pala.DesvioT < 0
      ? `${pala.CodigoEquipo} es la pala que más pierde, ${formatear(-pala.DesvioT, 0)} t. ` +
        `Estado: ${pala.Estado.toLowerCase()}, desde las ${pala.HoraInicioEstado}.`
      : "Las 4 palas van en plan o sobre él.";
  return (
    `<div class="sin-aviso"><p class="calma">Sin avisos a las ${corte.HoraCorte}</p>` +
    `<p class="motivo" data-prosa>${escapar(detalle)}</p></div>`
  );
}

/**
 * Avisos por prioridad, con la acción primero, el motivo debajo y las toneladas del equipo.
 * @param {object} datos - datos.json.
 * @param {object[]} palas - las palas, en orden.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function bloqueAvisos(datos, palas, corte, colores) {
  const desvios = Object.fromEntries(
    filas(datos, "equipos", "IdHora", corte.IdHora).map((equipo) => [equipo.IdEquipo, equipo.DesvioT]),
  );
  const avisos = filas(datos, "acciones", "IdHora", corte.IdHora).sort(
    (a, b) => a.Prioridad - b.Prioridad || a.CodigoRegla.localeCompare(b.CodigoRegla),
  );
  const cuerpo = avisos
    .map((aviso) => {
      const desvio = desvios[aviso.IdEquipo];
      return (
        `<div class="aviso" style="height:${ALTO_FILA_AVISO}px">${marcaPrioridad(aviso.Prioridad, LADO_MARCA, colores)}` +
        `<b class="codigo">${escapar(aviso.CodigoEquipo)}</b><div><p class="hacer">${escapar(aviso.Accion)}</p>` +
        `<p class="motivo">${escapar(quePasa(aviso))}</p></div>` +
        `<b class="toneladas-aviso">${desvio === null ? "sin plan" : `${conSigno(desvio, 0)} t`}</b></div>`
      );
    })
    .join("");
  return caja(
    AVISOS,
    `<div class="cabeza-avisos"><h2>Avisos por prioridad</h2>${avisos.length ? leyendaPrioridad(20, colores) : ""}</div>` +
      (cuerpo || sinAvisos(palas, corte)),
    "panel bloque-avisos",
  );
}

/**
 * Camiones produciendo al corte: la cifra, un ícono por camión y el desglose de los que no producen.
 * @param {object} datos - datos.json.
 * @param {object} corte - fila de cortes.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el bloque posicionado.
 */
function bloqueCamiones(datos, corte, colores) {
  const total = datos.consultas.turno[0].Camiones;
  const fuera = filas(datos, "flota", "IdHora", corte.IdHora)
    .filter((grupo) => grupo.Categoria !== "Productivo")
    .sort((a, b) => b.Camiones - a.Camiones || a.Causa.localeCompare(b.Causa));
  const produciendo = total - fuera.reduce((suma, grupo) => suma + grupo.Camiones, 0);
  const iconos =
    iconoCamion(LADO_CAMION, colores.tinta).repeat(produciendo) +
    iconoCamion(LADO_CAMION, colores.contexto, true).repeat(total - produciendo);
  const desglose = fuera
    .map((grupo) => `<li>${grupo.Camiones} ${escapar(CAUSAS_CORTAS[grupo.Causa] ?? grupo.Causa.toLowerCase())}</li>`)
    .join("");
  return caja(
    CAMIONES,
    `<h2>Camiones produciendo</h2><p class="cifra-grande">${produciendo}<span class="unidad-grande">de ${total}</span></p>` +
      `<div class="flota">${iconos}</div><ul class="desglose">${desglose}</ul>`,
    "panel bloque-camiones",
  );
}

/**
 * Titular con el turno cerrado.
 * @param {number} brecha - real menos plan, en toneladas.
 * @param {object} pala - la pala que más pierde.
 * @returns {string} la frase.
 */
function titularCierre(brecha, pala) {
  const [total, falta] = [brecha, pala.DesvioT].map((valor) => formatear(Math.abs(valor), 0));
  if (brecha < 0) {
    return pala.DesvioT < brecha
      ? `El turno cerró ${total} t bajo el plan, y ${pala.CodigoEquipo} quedó ${falta} abajo`
      : `El turno cerró ${total} t bajo el plan, y ${falta} son de ${pala.CodigoEquipo}`;
  }
  return pala.DesvioT < 0
    ? `El turno cerró ${total} t sobre el plan, aunque ${pala.CodigoEquipo} quedó ${falta} abajo`
    : `El turno cerró ${total} t sobre el plan, con las 4 palas en plan`;
}

/**
 * Titular con el turno abierto o cerrado: cuánto falta o sobra y qué pala lo explica.
 * @param {object} corte - fila de cortes.
 * @param {object} pala - la pala que más pierde.
 * @returns {string} la frase.
 */
function titularTurno(corte, pala) {
  const brecha = corte.DesvioT;
  if (corte.HorasRestantes === 0) {
    return titularCierre(brecha, pala);
  }
  const [total, falta] = [brecha, pala.DesvioT].map((valor) => formatear(Math.abs(valor), 0));
  if (brecha < 0) {
    return pala.DesvioT < brecha
      ? `${pala.CodigoEquipo} va ${falta} t bajo su plan y las demás palas recuperan ${formatear(brecha - pala.DesvioT, 0)}`
      : `Faltan ${total} t para ir en plan, y ${falta} son de ${pala.CodigoEquipo}`;
  }
  return pala.DesvioT < 0
    ? `El turno va ${total} t sobre el plan, aunque a ${pala.CodigoEquipo} le faltan ${falta}`
    : `El turno va ${total} t sobre el plan y ninguna pala está atrasada`;
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @param {object} corte - fila de cortes del corte elegido.
 * @returns {{titular: string, contenido: string}} el titular y el marcado.
 */
export function dibujarTurno(datos, colores, corte) {
  const palas = ordenarPalas(datos, corte);
  return {
    titular: titularTurno(corte, palas[0]),
    contenido:
      caja(
        PROTAGONISTA,
        FILETES.map((x) => `<i class="abs filete" style="left:${x}px"></i>`).join(""),
        "protagonista",
      ) +
      bloqueCifra(TONELADAS, {
        clase: "toneladas",
        titulo: "Toneladas al corte",
        cifra: formatear(corte.RealCorteT, 0),
        unidad: "t",
        notas: [`${conSignoCifra(corte.DesvioPct)} % vs plan`],
      }) +
      bloqueAvance(corte, colores) +
      bloqueRitmo(corte) +
      bloquePalas(palas, corte, colores) +
      bloqueAvisos(datos, palas, corte, colores) +
      bloqueCamiones(datos, corte, colores),
  };
}
