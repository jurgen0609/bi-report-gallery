// Propósito : dibuja los dos overlays del reporte: «¿Cómo leer?» (el corte, cómo se cuenta una tonelada, la prioridad
//             y el modelo de tiempos de GMG) y «Origen y cifras de control» (semilla, guion y C1 a C13).
// Entradas  : datos.json (reglas, control, cuadre y origen) y los colores de los tokens.
// Salidas   : el marcado de cada overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, formatear, marcaPrioridad } from "./comun.js";

const ZONA_LEER = { x: 1300, y: 84, w: 620, h: 996 };
const ZONA_ORIGEN = { x: 110, y: 130, w: 1700, h: 740 };
const LADO_MARCA = 22;
const SECCIONES_LEER = [
  {
    titulo: "La hora de corte",
    texto:
      "Cada cifra mira el turno hasta la hora de corte; lo de después queda fuera. Un evento sin cerrar se ve en " +
      "curso; uno programado, con su fin previsto.",
  },
  {
    titulo: "Cómo se cuenta una tonelada",
    texto:
      "Una tonelada cuenta en la hora en que se descarga. El plan al corte suma el de las horas cerradas: el de una " +
      "pala, de su plan horario; el de un camión, el de la mina entre los camiones programados, sin sumarse.",
  },
  {
    titulo: "Ritmo para cerrar en plan",
    texto:
      "Lo que falta para el plan del turno, dividido entre las horas que quedan. Se compara con la mejor hora cerrada " +
      "hasta el corte: si pide más que esa hora, va en ámbar.",
  },
  {
    titulo: "Disponibilidad, uso y eficiencia",
    texto:
      "Según GMG (2020), en los camiones y del inicio del turno al corte: disponibilidad física, Tiempo Disponible " +
      "sobre Programado; uso, Operativo sobre Disponible; eficiencia, de Trabajo sobre Operativo. Van en gris porque " +
      "no tienen plan: la referencia son los otros turnos de la misma letra al mismo corte.",
  },
  {
    titulo: "Espera en cola y ciclo",
    texto:
      "Espera más larga: la del camión que más lleva en cola al corte. Media: por ciclo, de la hora anterior al " +
      "corte. Ciclo medio: las vueltas completas de cada camión.",
  },
  {
    titulo: "Tres lecturas que no son errores",
    texto:
      "La última hora tiene menos plan por el cambio de turno, pero la flota no frena: el turno suele cerrar sobre " +
      "el plan. Un mantenimiento programado que termina con el turno entra en A4 en la última hora. En la primera " +
      "hora, la mejor hora es la única cerrada y casi ningún camión ha descargado todavía.",
  },
];
const DESCRIPCIONES_CIFRA = {
  c01_plan_turno_t: "C1 Plan del turno (t)",
  c01_plan_turno_p01_t: "C1 Plan del turno, P-01 (t)",
  c01_plan_turno_p02_t: "C1 Plan del turno, P-02 (t)",
  c01_plan_turno_p03_t: "C1 Plan del turno, P-03 (t)",
  c01_plan_turno_p04_t: "C1 Plan del turno, P-04 (t)",
  c02_plan_corte_t: "C2 Plan al corte de las 14:00 (t)",
  c02_plan_corte_p01_t: "C2 Plan al corte, P-01 (t)",
  c02_plan_corte_p02_t: "C2 Plan al corte, P-02 (t)",
  c02_plan_corte_p03_t: "C2 Plan al corte, P-03 (t)",
  c02_plan_corte_p04_t: "C2 Plan al corte, P-04 (t)",
  c03_calendario_mayor_min: "C3 Calendario, máximo por equipo (min)",
  c03_calendario_menor_min: "C3 Calendario, mínimo por equipo (min)",
  c03_calendario_periodo_min: "C3 Calendario del período (min)",
  c04_plan_periodo_t: "C4 Plan del período (t)",
  c05_toneladas_periodo_t: "C5 Toneladas del período",
  c05_toneladas_turno_t: "C5 Toneladas del turno",
  c05_toneladas_turno_p01_t: "C5 Toneladas del turno, P-01",
  c05_toneladas_turno_p02_t: "C5 Toneladas del turno, P-02",
  c05_toneladas_turno_p03_t: "C5 Toneladas del turno, P-03",
  c05_toneladas_turno_p04_t: "C5 Toneladas del turno, P-04",
  c05_toneladas_turno_destino1_t: "C5 Toneladas a la chancadora",
  c05_toneladas_turno_destino2_t: "C5 Toneladas al Botadero Este",
  c05_toneladas_turno_destino3_t: "C5 Toneladas al Botadero Oeste",
  c06_equipos_turno_incompletos: "C6 Equipos y turnos sin 720 min",
  c07_voladura_min: "C7 Voladura (min)",
  c07_detencion_corte_min: "C7 C-14 detenido al corte (min)",
  c07_cambio_frente_corte_min: "C7 P-04 en cambio de frente (min)",
  c07_limpieza_min: "C7 Limpieza de P-03 (min)",
  c07_mantenimiento_min: "C7 Mantenimiento de C-19 (min)",
  c07_refrigerio_min: "C7 Refrigerio (min)",
  c08_disponibilidad_corte_pct: "C8 Disponibilidad física (%)",
  c09_uso_corte_pct: "C9 Uso de la disponibilidad (%)",
  c10_filas: "C10 Filas de la lista de acción",
  c10_a1_id_equipo: "C10 A1, id del equipo (C-14)",
  c10_a2_id_equipo: "C10 A2, id del equipo (P-03)",
  c10_a2_camiones_en_cola: "C10 A2, camiones en cola",
  c10_a2_espera_mayor_min: "C10 A2, espera mayor (min)",
  c10_a3_id_equipo: "C10 A3, id del equipo (C-07)",
  c10_a3_desvio_pct: "C10 A3, acarreo sobre el estándar (%)",
  c10_a4_id_equipo: "C10 A4, id del equipo (P-04)",
  c11_toneladas_corte_t: "C11 Toneladas al corte de las 14:00",
  c12_cumplimiento_pct: "C12 Cumplimiento sin guion (%)",
  c12_disponibilidad_pct: "C12 Disponibilidad sin guion (%)",
  c12_uso_pct: "C12 Uso sin guion (%)",
  c13_ritmo_requerido_tph: "C13 Ritmo requerido a las 14:00 (t/h)",
};
const GUION = [
  ["07:00", "C-19 en mantenimiento programado todo el turno"],
  ["09:40", "Voladura en el banco 3, hasta las 10:20"],
  ["10:30", "C-07 hace el acarreo cargado 30 % sobre el estándar"],
  ["12:00", "Refrigerio escalonado de los camiones, hasta las 13:00"],
  ["13:12", "C-14 se detiene sin registrar causa"],
  ["13:30", "P-04 empieza un cambio de frente, fin previsto 14:30"],
  ["13:35", "P-03 limpia el frente hasta las 13:55"],
  ["14:12", "C-14 registra la causa: falla, hasta las 15:42"],
];

/**
 * Tabla de las reglas de la lista de acción, con su marca.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la tabla.
 */
function tablaReglas(datos, colores) {
  const filas = datos.consultas.reglas
    .map(
      (regla) =>
        `<tr><td>${marcaPrioridad(regla.Prioridad, LADO_MARCA, colores)}</td><td class="fuerte">${regla.CodigoRegla}</td>` +
        `<td>${escapar(regla.Condicion)}. <span class="suave">${escapar(regla.Accion)}.</span></td></tr>`,
    )
    .join("");
  return `<table class="reglas">${filas}</table>`;
}

/**
 * Dibuja el overlay «¿Cómo leer?» como un panel lateral.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarComoLeer(datos, colores) {
  const secciones = SECCIONES_LEER.map(
    (seccion) => `<h3>${escapar(seccion.titulo)}</h3><p>${escapar(seccion.texto)}</p>`,
  );
  const prioridad =
    `<h3>Prioridad: forma y color</h3><p>Gris para lo que va en plan; ámbar y rojo solo en lo que pide acción, ` +
    `siempre con su forma. Las reglas se evalúan en el minuto del corte:</p>${tablaReglas(datos, colores)}`;
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Cómo leer este reporte</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    secciones.slice(0, 3).join("") +
    prioridad +
    secciones.slice(3).join("");
  return caja(ZONA_LEER, contenido, "overlay lateral");
}

/**
 * Filas de la tabla de control: Python, SQL, este reporte y DAX de cada cifra.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string[]} una fila de tabla por cifra, en orden de código.
 */
function filasControl(datos, colores) {
  const deDbt = Object.fromEntries(datos.consultas.control.map((cifra) => [cifra.Codigo, cifra.Valor]));
  const delPrototipo = Object.fromEntries(datos.cuadre.map((entrada) => [entrada.cifra, entrada]));
  return Object.entries(datos.origen.totales)
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([cifra, valor]) => {
      // Cada cálculo se muestra con los decimales que fija el manifiesto para esa cifra.
      const decimales = valor.includes(".") ? valor.split(".")[1].length : 0;
      const sql = Number(deDbt[cifra]);
      const prototipo = delPrototipo[cifra];
      const cuadra = sql === Number(valor) && (prototipo === undefined || prototipo.cuadra);
      const delReporte = prototipo ? formatear(Number(prototipo.obtenido), decimales) : "no se muestra";
      return (
        `<tr><td>${escapar(DESCRIPCIONES_CIFRA[cifra] ?? cifra)}</td><td class="num">${formatear(Number(valor), decimales)}</td>` +
        `<td class="num">${formatear(sql, decimales)}</td><td class="num ${prototipo ? "" : "suave"}">${delReporte}</td>` +
        `<td class="num suave">en R4</td>` +
        `<td class="fuerte" style="color:${cuadra ? colores.tinta : colores.falla}">${cuadra ? "Cuadra" : "No cuadra"}</td></tr>`
      );
    });
}

/**
 * Dibuja el overlay «Origen y cifras de control», con los tres cálculos de cada cifra en dos tablas.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarOrigen(datos, colores) {
  const filas = filasControl(datos, colores);
  const mitad = Math.ceil(filas.length / 2);
  const cabeza =
    "<thead><tr><th>Cifra</th><th>Python</th><th>SQL (dbt)</th><th>Este reporte</th><th>DAX</th><th>Estado</th></tr></thead>";
  const tabla = (parte) => `<table>${cabeza}<tbody>${parte.join("")}</tbody></table>`;
  const guion = GUION.map(([hora, texto]) => `<li><b>${hora}</b> ${escapar(texto)}</li>`).join("");
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Origen y cifras de control</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    `<div class="origen"><div class="origen-texto">` +
    `<h3>De dónde sale cada cifra</h3><p>Minera Cuprandes es una mina ficticia. Sus datos salen de una simulación ` +
    `de flota con semilla ${datos.origen.semilla}: dos corridas dan los mismos bytes. Los parámetros son supuestos ` +
    `escritos, del orden de un tajo grande de cobre; ninguno viene de una mina real.</p>` +
    `<h3>Guion del turno de referencia, 30/09 A</h3><ul>${guion}</ul>` +
    `<h3>Modelo de tiempos</h3><p>Disponibilidad, uso y eficiencia siguen la guía de GMG «Marco normalizado de ` +
    `clasificación del tiempo para equipos móviles en la minería a cielo abierto» (2020), en su versión oficial en ` +
    `español.</p></div>` +
    `<div class="origen-tabla"><h3>Cifras de control: tres cálculos que tienen que coincidir, sin tolerancia</h3>` +
    `<div class="dos-tablas">${tabla(filas.slice(0, mitad))}${tabla(filas.slice(mitad))}</div></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal");
}
