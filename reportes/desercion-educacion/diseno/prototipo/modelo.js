// Propósito : dibuja la página 2, «Desempeño del modelo», sobre todos los alumnos: cuántos de los que abandonaron
//             encuentra cada método con las mismas llamadas, un punto por alumno, y con más llamadas (P3); si se cumple
//             lo que dice (P4), si encuentra igual a cada grupo (P5) y qué pesa más en el puntaje, con la prueba sin los
//             3 datos de fecha dudosa (P6).
// Entradas  : datos.json y los colores de los tokens. No se filtra por carrera ni por turno.
// Salidas   : el titular, el contexto y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  entero,
  escapar,
  formatear,
  iniciarMayuscula,
  leerVariable,
  metrica,
  porcentajeDato,
  ventaja,
} from "./comun.js";
import { METODOS, campoPuntos, curvas, ejes, enCapacidad, escalas } from "./graficos.js";

const ZONAS = {
  metodos: { x: 136, y: 128, w: 880, h: 328 },
  curva: { x: 1080, y: 128, w: 792, h: 328 },
  cumple: { x: 136, y: 496, w: 464, h: 536 },
  grupos: { x: 664, y: 496, w: 560, h: 536 },
  pesos: { x: 1288, y: 496, w: 584, h: 536 },
};
// Umbral que el modelo tenía que superar sobre la regla para usarse (D4), en puntos.
const VENTAJA_PEDIDA = 5;
// Internacional no se muestra porque repite nacionalidad.
// Cómo se nombra cada grupo dentro de una frase: «los de 19 años o menos».
const FRASES_GRUPO = {
  hombre: "hombres",
  mujer: "mujeres",
  otra: "de otra nacionalidad",
  portuguesa: "de nacionalidad portuguesa",
  otro: "con otro estado civil",
  soltero: "solteros",
  "19 o menos": "de 19 años o menos",
  "20 a 24": "de 20 a 24 años",
  "25 o más": "de 25 años o más",
  no: "sin beca",
  sí: "con beca",
};
const RASGOS = ["Género", "Nacionalidad", "Estado civil", "Edad al ingresar", "Beca"];
const FECHA_DUDOSA = ["pension_al_dia", "deudor", "becario"];
const PESOS_VISIBLES = 12;
// Los 284 abandonos caben en 5 filas al ancho de su columna.
const CAMPO = { porColumna: 5, paso: 10.9, radio: 4 };
const OPACIDAD_NO_HALLADO = 0.28;
const GRAFICO_CURVA = { ancho: 792, alto: 274, izquierda: 44, abajo: 28, arriba: 10, derecha: 14 };
const GRAFICO_CUMPLE = { ancho: 464, alto: 466, izquierda: 50, abajo: 46, arriba: 12, derecha: 22 };
const MARCAS_LLAMADAS = [0, 200, 400, 600, 885];
const MARCAS_ABANDONOS = [0, 100, 200, 284];
const MARCAS_PORCENTAJE = [0, 0.25, 0.5, 0.75, 1];

/**
 * Los que abandonaron, un punto por cada uno, con los que encuentra cada método encendidos. El azar es un promedio y
 * se dibuja redondeado.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarMetodos(datos, colores) {
  const resumen = datos.consultas.resumen[0];
  const abandonos = Array.from({ length: resumen.Abandonos });
  const filas = [...METODOS].reverse().map(({ clave, nombre, rol }) => {
    const { Hallados, Recall } = enCapacidad(datos, clave);
    const hallados = Math.round(Hallados);
    const texto = Number.isInteger(Hallados) ? entero(Hallados) : formatear(Hallados);
    const { marcado, ancho, alto } = campoPuntos(abandonos, CAMPO, (_, indice) =>
      indice < hallados ? { color: colores[rol] } : { color: colores.contexto, opacidad: OPACIDAD_NO_HALLADO },
    );
    return (
      `<div class="metodo ${clave}"><span>${iniciarMayuscula(nombre)}</span><b>${texto}</b>` +
      `<svg width="${Math.ceil(ancho)}" height="${Math.ceil(alto)}" aria-hidden="true">${marcado}</svg>` +
      `<span class="num suave">${porcentajeDato(Recall)}</span></div>`
    );
  });
  return caja(
    ZONAS.metodos,
    `<h2>Abandonos encontrados por método</h2><p class="sub" data-prosa>Con ${resumen.Capacidad} llamadas, el modelo ` +
      `encuentra ${resumen.HalladosModelo - resumen.HalladosRegla} más que la regla simple.</p>${filas.join("")}` +
      `<p class="sub">Al elegirlo superó a la regla por <b>${ventaja(datos, "media de validación")} puntos</b> y se ` +
      `pedían ${VENTAJA_PEDIDA}. En la prueba final, por <b>${ventaja(datos, "prueba")}</b>.</p>`,
  );
}

/**
 * La curva completa: abandonos encontrados por cada método, de ninguna llamada a llamar a todos.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarCurva(datos, colores) {
  const resumen = datos.consultas.resumen[0];
  const limite = { llamadas: resumen.Alumnos, abandonos: resumen.Abandonos };
  const escala = escalas(GRAFICO_CURVA, { x: limite.llamadas, y: limite.abandonos });
  const marcar = (valores) => valores.map((valor) => ({ valor, texto: entero(valor) }));
  const xCapacidad = escala.x(resumen.Capacidad);
  const rotulos =
    `<text x="${xCapacidad + 8}" y="${escala.y(0) - 10}" class="rotulo-fuerte">${resumen.Capacidad} llamadas</text>` +
    `<text x="${escala.x(318)}" y="${escala.y(252)}" text-anchor="end" class="rotulo-modelo">modelo</text>` +
    `<text x="${escala.x(345)}" y="${escala.y(192)}" class="rotulo-regla">regla simple</text>` +
    `<text x="${escala.x(540)}" y="${escala.y(140)}" class="eje">al azar</text>` +
    `<text x="${escala.x(limite.llamadas)}" y="${escala.y(0) - 10}" text-anchor="end" class="eje">alumnos llamados</text>`;
  return caja(
    ZONAS.curva,
    `<h2>Abandonos encontrados según llamadas</h2><p class="sub">La raya marca las ${resumen.Capacidad} llamadas de la semana.</p>` +
      `<svg width="${GRAFICO_CURVA.ancho}" height="${GRAFICO_CURVA.alto}" role="img" ` +
      `aria-label="Abandonos encontrados según cuántos alumnos se llamen, con cada método">` +
      `${ejes(escala, marcar(MARCAS_LLAMADAS), marcar(MARCAS_ABANDONOS), colores)}${curvas(datos, escala, limite, colores)}${rotulos}</svg>`,
  );
}

/**
 * Si se cumple lo que dice el modelo: el riesgo que estimó vs lo que pasó, en 10 grupos de alumnos.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarCumple(datos, colores) {
  const escala = escalas(GRAFICO_CUMPLE, { x: 1, y: 1 });
  const marcas = MARCAS_PORCENTAJE.map((valor) => ({ valor, texto: `${100 * valor} %` }));
  const diagonal =
    `<line x1="${escala.x(0)}" y1="${escala.y(0)}" x2="${escala.x(1)}" y2="${escala.y(1)}" ` +
    `stroke="${colores.contexto}" stroke-width="2" stroke-dasharray="2 5"/>`;
  const puntos = datos.consultas.calibracion
    .map(
      (fila) =>
        `<circle cx="${escala.x(fila.ProbabilidadMedia)}" cy="${escala.y(fila.TasaReal)}" r="7" fill="${colores.principal}" ` +
        `stroke="${colores.lienzo}" stroke-width="2"><title>Riesgo de ${porcentajeDato(fila.ProbabilidadMedia)}, abandonan ` +
        `${porcentajeDato(fila.TasaReal)}</title></circle>`,
    )
    .join("");
  const rotulos =
    `<text x="${escala.x(0.02)}" y="${escala.y(0.95)}" class="eje">abandonan</text>` +
    `<text x="${escala.x(1)}" y="${GRAFICO_CUMPLE.alto - 4}" text-anchor="end" class="eje">riesgo estimado</text>`;
  return caja(
    ZONAS.cumple,
    `<h2>Riesgo estimado vs abandono real</h2>` +
      `<p class="sub" data-prosa>Se cumple mejor en los extremos.</p>` +
      `<svg width="${GRAFICO_CUMPLE.ancho}" height="${GRAFICO_CUMPLE.alto}" role="img" ` +
      `aria-label="Riesgo estimado por el modelo vs los que abandonaron">${ejes(escala, marcas, marcas, colores)}${diagonal}${puntos}${rotulos}</svg>`,
  );
}

/**
 * Un punto sobre una línea, en la posición de su valor.
 * @param {number} fraccion - de 0 a 1.
 * @param {boolean} enFoco - si lleva el color de la marca; si no, el de lo que acompaña.
 * @param {number} [referencia] - la posición de la raya de referencia, de 0 a 1.
 * @returns {string} el marcado.
 */
function dibujarPosicion(fraccion, enFoco, referencia) {
  const raya =
    referencia === undefined ? "" : `<i class="referencia" style="left:${(100 * referencia).toFixed(2)}%"></i>`;
  return `<span class="linea">${raya}<i class="punto${enFoco ? " foco" : ""}" style="left:${(100 * fraccion).toFixed(2)}%"></i></span>`;
}

/**
 * El grupo al que más abandonos le faltan para encontrarse al ritmo del total. Se mide en abandonos y no en puntos: un
 * grupo chico puede tener el peor porcentaje y explicar poco. De los que tienen muy pocos alumnos no se concluye (D11).
 * @param {object} datos - datos.json.
 * @returns {object} la fila del grupo.
 */
function grupoEnFoco(datos) {
  const { Abandonos, HalladosModelo } = datos.consultas.resumen[0];
  const faltantes = (grupo) => (grupo.Abandonos * HalladosModelo) / Abandonos - grupo.Hallados;
  return datos.consultas.grupos
    .filter((grupo) => !grupo.GrupoChico)
    .reduce((mayor, grupo) => (faltantes(grupo) > faltantes(mayor) ? grupo : mayor));
}

/**
 * Si encuentra igual a cada grupo de alumnos, con la raya de lo que encuentra en el total y, en color, el que pide un
 * seguimiento aparte.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
function dibujarGrupos(datos) {
  const total = metrica(datos, "logística", "K2", "prueba");
  const foco = grupoEnFoco(datos);
  const frase = FRASES_GRUPO[foco.Grupo];
  const filas = RASGOS.flatMap((rasgo) =>
    datos.consultas.grupos
      .filter((grupo) => grupo.Rasgo === rasgo)
      .map((grupo, indice) => {
        const chico = grupo.GrupoChico ? ", muy pocos" : "";
        const clases = `grupo${indice === 0 ? " primero" : ""}${grupo === foco ? " en-foco" : ""}`;
        return (
          `<div class="${clases}"><span class="suave">${indice === 0 ? escapar(rasgo) : ""}</span>` +
          `<span>${escapar(grupo.Grupo)}${chico}</span>${dibujarPosicion(grupo.Recall, grupo === foco, total)}` +
          `<span class="num">${porcentajeDato(grupo.Recall)}</span>` +
          `<span class="num suave">${grupo.Hallados} de ${grupo.Abandonos}</span></div>`
        );
      }),
  );
  return caja(
    ZONAS.grupos,
    `<h2>Abandonos encontrados por grupo</h2><div class="sub con-leyenda"><p data-prosa>${iniciarMayuscula(frase.replace(/^de /, ""))}: ` +
      `${porcentajeDato(foco.Recall)} vs ${porcentajeDato(total)} del total.</p><span class="llave raya">Total</span></div>` +
      `<div class="filas">${filas.join("")}</div>` +
      `<p class="accion" data-prosa>Dar un seguimiento aparte a este grupo.</p>`,
  );
}

/**
 * Lo que concluyen los pesos: cuál manda. El dato se nombra sin el semestre, que ya está en el contexto.
 * @param {object} datos - datos.json.
 * @param {object[]} pesos - las filas de pesos, de mayor a menor.
 * @returns {string} la frase.
 */
function concluirPesos(datos, [primero]) {
  const mayor = leerVariable(datos, primero.Variable).Etiqueta.replace(" en el 1er semestre", "");
  return `Primero, las ${mayor.toLowerCase()}.`;
}

/**
 * Los datos que más pesan en el puntaje (D35) y lo que encuentra el modelo sin los 3 de fecha dudosa.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
function dibujarPesos(datos) {
  const resumen = datos.consultas.resumen[0];
  const pesos = datos.consultas.pesos
    .filter((fila) => fila.Modelo === "completo")
    .sort((a, b) => b.Peso - a.Peso)
    .slice(0, PESOS_VISIBLES);
  const filas = pesos.map((peso) => {
    const variable = leerVariable(datos, peso.Variable);
    const marca = FECHA_DUDOSA.includes(peso.Variable) ? " *" : "";
    return (
      `<div class="peso"><span class="vigilar">${escapar(variable.Etiqueta)}${marca}</span>` +
      `${dibujarPosicion(peso.Peso / pesos[0].Peso, variable.Atendible)}<span class="num">${formatear(peso.Peso)}</span></div>`
    );
  });
  const halladosSin = Math.round(metrica(datos, "sensibilidad", "K2", "prueba") * resumen.Abandonos);
  return caja(
    ZONAS.pesos,
    `<h2>Datos con más peso en el puntaje</h2><p class="sub" data-prosa>${concluirPesos(datos, pesos)}</p>` +
      `<p class="sub leyenda"><span class="llave foco">Se puede conversar</span><span class="llave">Contexto</span></p>` +
      `<div class="filas">${filas.join("")}</div>` +
      `<p class="nota">* Sin pensión, deuda ni beca, el modelo encuentra ${halladosSin} abandonos.</p>`,
  );
}

/**
 * El titular: lo que encuentra la lista y el grupo donde encuentra menos de lo que debería.
 * @param {object} datos - datos.json.
 * @returns {string} el titular.
 */
function titular(datos) {
  const resumen = datos.consultas.resumen[0];
  if (resumen.MetodoLista !== "modelo") {
    return `El modelo no superó a la regla simple por ${VENTAJA_PEDIDA} puntos y la lista usa la regla`;
  }
  const foco = grupoEnFoco(datos);
  return (
    `De los ${resumen.Abandonos} abandonos, la lista encuentra ${resumen.HalladosModelo}, pero solo ` +
    `${foco.Hallados} de los ${foco.Abandonos} ${FRASES_GRUPO[foco.Grupo]}`
  );
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado; la página no se filtra.
 * @param {{colores: Record<string, string>}} recursos - los colores.
 * @returns {{titular: string, contexto: string, contenido: string}} el titular, el contexto y el marcado de la página.
 */
export function dibujarModelo(datos, estado, { colores }) {
  return {
    titular: titular(datos),
    contexto: `Corte al cierre del 1er semestre. Medido con ${datos.consultas.resumen[0].Alumnos} alumnos que el modelo nunca vio.`,
    contenido:
      dibujarMetodos(datos, colores) +
      dibujarCurva(datos, colores) +
      dibujarCumple(datos, colores) +
      dibujarGrupos(datos) +
      dibujarPesos(datos),
  };
}
