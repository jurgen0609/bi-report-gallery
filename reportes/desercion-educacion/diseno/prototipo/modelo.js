// Propósito : dibuja la página 2, «Cómo decide el modelo», sobre todos los alumnos: cuántos abandonos encuentra cada
//             método según cuántos se llamen (P3), si se cumple lo que dice (P4), si encuentra igual a cada grupo (P5)
//             y qué pesa más en el puntaje, con la prueba sin los 3 datos de fecha dudosa (P6).
// Entradas  : datos.json y los colores de los tokens. No se filtra por carrera ni por turno.
// Salidas   : el titular y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import {
  barra,
  caja,
  escapar,
  formatear,
  iniciarMayuscula,
  leerVariable,
  metrica,
  porcentaje,
  ventaja,
} from "./comun.js";
import { METODOS, curvas, ejes, enCapacidad, escalas } from "./graficos.js";

const ZONAS = {
  curva: { x: 296, y: 120, w: 1043, h: 500 },
  cumple: { x: 1363, y: 120, w: 509, h: 500 },
  grupos: { x: 296, y: 644, w: 776, h: 388 },
  pesos: { x: 1096, y: 644, w: 776, h: 388 },
};
// Umbral que el modelo tenía que superar sobre la regla para usarse (D4), en puntos.
const VENTAJA_PEDIDA = 5;
// Internacional no se muestra porque repite nacionalidad.
const RASGOS = ["Género", "Nacionalidad", "Estado civil", "Edad al ingresar", "Beca"];
const FECHA_DUDOSA = ["pension_al_dia", "deudor", "becario"];
const PESOS_VISIBLES = 12;
const GRAFICO_CURVA = { ancho: 720, alto: 414, izquierda: 44, abajo: 44, arriba: 12, derecha: 20 };
const GRAFICO_CUMPLE = { ancho: 465, alto: 418, izquierda: 46, abajo: 44, arriba: 12, derecha: 24 };
const MARCAS_LLAMADAS = [0, 200, 400, 600, 885];
const MARCAS_ABANDONOS = [0, 100, 200, 284];
const MARCAS_PORCENTAJE = [0, 0.25, 0.5, 0.75, 1];

/**
 * La curva completa: abandonos encontrados por cada método, de ninguna llamada a llamar a todos.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCurva(datos, colores) {
  const resumen = datos.consultas.resumen[0];
  const limite = { llamadas: resumen.Alumnos, abandonos: resumen.Abandonos };
  const escala = escalas(GRAFICO_CURVA, { x: limite.llamadas, y: limite.abandonos });
  const marcar = (valores) => valores.map((valor) => ({ valor, texto: formatear(valor, 0) }));
  const xCapacidad = escala.x(resumen.Capacidad);
  const rotulos =
    `<text x="${xCapacidad + 8}" y="${escala.y(0) - 10}" class="rotulo-fuerte">${resumen.Capacidad} llamadas</text>` +
    `<text x="${escala.x(340)}" y="${escala.y(252)}" text-anchor="end" class="rotulo-modelo">modelo</text>` +
    `<text x="${escala.x(345)}" y="${escala.y(205)}" class="rotulo-regla">regla simple</text>` +
    `<text x="${escala.x(520)}" y="${escala.y(142)}" class="eje">al azar</text>` +
    `<text x="${escala.x(limite.llamadas)}" y="${GRAFICO_CURVA.alto - 5}" text-anchor="end" class="eje">alumnos llamados</text>`;
  return caja(
    ZONAS.curva,
    `<h2>Si se llama a los de mayor riesgo, ¿cuántos abandonos se encuentran?</h2>` +
      `<p class="sub" data-prosa>De ${resumen.Abandonos} abandonos en total</p>` +
      `<div class="fila-panel"><svg width="${GRAFICO_CURVA.ancho}" height="${GRAFICO_CURVA.alto}" role="img" ` +
      `aria-label="Abandonos encontrados según cuántos alumnos se llamen, con cada método">` +
      `${ejes(escala, marcar(MARCAS_LLAMADAS), marcar(MARCAS_ABANDONOS), colores)}${curvas(datos, escala, limite, colores)}${rotulos}</svg>` +
      `${dibujarComparacion(datos)}</div>`,
    "panel",
  );
}

/**
 * El costado de la curva: lo que encuentra cada método con las llamadas de la semana y la ventaja del modelo, al
 * elegirlo y en la prueba final.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado.
 */
function dibujarComparacion(datos) {
  const resumen = datos.consultas.resumen[0];
  const filas = [...METODOS].reverse().map(({ clave, nombre }) => {
    const { Hallados, Recall } = enCapacidad(datos, clave);
    const texto = formatear(Hallados, Number.isInteger(Hallados) ? 0 : 1);
    return (
      `<div class="metodo ${clave}"><span>${iniciarMayuscula(nombre)}</span><b>${texto}</b>` +
      `<span class="num suave">${porcentaje(Recall)}</span></div>`
    );
  });
  return (
    `<div class="costado"><h3>Con ${resumen.Capacidad} llamadas encuentra</h3>${filas.join("")}` +
    `<h3>Ventaja sobre la regla</h3>` +
    `<p class="ventaja" data-prosa><b>${ventaja(datos, "media de validación")}</b> puntos al elegirlo; se pedían ${VENTAJA_PEDIDA}</p>` +
    `<p class="ventaja" data-prosa><b>${ventaja(datos, "prueba")}</b> puntos en la prueba final</p></div>`
  );
}

/**
 * Si se cumple lo que dice el modelo: el riesgo que dijo contra lo que pasó, en 10 grupos de alumnos.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCumple(datos, colores) {
  const grupos = datos.consultas.calibracion;
  const escala = escalas(GRAFICO_CUMPLE, { x: 1, y: 1 });
  const marcas = MARCAS_PORCENTAJE.map((valor) => ({ valor, texto: `${100 * valor} %` }));
  const diagonal =
    `<line x1="${escala.x(0)}" y1="${escala.y(0)}" x2="${escala.x(1)}" y2="${escala.y(1)}" ` +
    `stroke="${colores.contexto}" stroke-width="2" stroke-dasharray="2 5"/>`;
  const puntos = grupos
    .map(
      (fila) =>
        `<circle cx="${escala.x(fila.ProbabilidadMedia)}" cy="${escala.y(fila.TasaReal)}" r="7" fill="${colores.principal}" ` +
        `stroke="${colores.panel}" stroke-width="2"><title>Dice ${porcentaje(fila.ProbabilidadMedia)}, abandonan ` +
        `${porcentaje(fila.TasaReal)}</title></circle>`,
    )
    .join("");
  const rotulos =
    `<text x="${escala.x(0.02)}" y="${escala.y(0.95)}" class="eje">abandonan</text>` +
    `<text x="${escala.x(1)}" y="${GRAFICO_CUMPLE.alto - 5}" text-anchor="end" class="eje">riesgo que dijo el modelo</text>`;
  return caja(
    ZONAS.cumple,
    `<h2>Cuando dice 40 %, ¿abandonan 4 de cada 10?</h2>` +
      `<p class="sub" data-prosa>Sobre la línea, se cumple justo</p>` +
      `<svg class="grafico" width="${GRAFICO_CUMPLE.ancho}" height="${GRAFICO_CUMPLE.alto}" role="img" ` +
      `aria-label="Riesgo que dijo el modelo contra los que abandonaron">${ejes(escala, marcas, marcas, colores)}${diagonal}${puntos}${rotulos}</svg>`,
    "panel",
  );
}

/**
 * Si encuentra igual a cada grupo de alumnos, con la marca de lo que encuentra en el total.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado del panel.
 */
function dibujarGrupos(datos) {
  const total = metrica(datos, "logística", "K2", "prueba");
  const filas = RASGOS.flatMap((rasgo) =>
    datos.consultas.grupos
      .filter((grupo) => grupo.Rasgo === rasgo)
      .map((grupo, indice) => {
        const chico = grupo.GrupoChico ? " (muy pocos)" : "";
        return (
          `<div class="grupo${indice === 0 ? " primero" : ""}"><span class="suave">${indice === 0 ? escapar(rasgo) : ""}</span>` +
          `<span>${escapar(grupo.Grupo)}${chico}</span><span class="num">${grupo.Alumnos}</span>` +
          `<span class="num">${grupo.Hallados} de ${grupo.Abandonos}</span>` +
          `<span class="con-marca" style="--total:${(100 * total).toFixed(2)}%">${barra(grupo.Recall, true)}</span>` +
          `<span class="num">${porcentaje(grupo.Recall)}</span></div>`
        );
      }),
  );
  return caja(
    ZONAS.grupos,
    `<h2>¿Encuentra igual a cada grupo de alumnos?</h2>` +
      `<p class="sub" data-prosa>La raya es el total, ${porcentaje(total)}</p>` +
      `<div class="grupo encabezado"><span></span><span>Grupo</span><span class="num">Alumnos</span>` +
      `<span class="num">Encuentra</span><span></span><span></span></div>${filas.join("")}`,
    "panel panel-denso",
  );
}

/**
 * Los datos que más pesan en el puntaje (D35) y lo que encuentra el modelo sin los 3 de fecha dudosa.
 * @param {object} datos - datos.json.
 * @returns {string} el marcado del panel.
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
      `${barra(peso.Peso / pesos[0].Peso, variable.Atendible)}<span class="num">${formatear(peso.Peso, 2)}</span></div>`
    );
  });
  const halladosSin = Math.round(metrica(datos, "sensibilidad", "K2", "prueba") * resumen.Abandonos);
  return caja(
    ZONAS.pesos,
    `<h2>¿Qué pesa más en el puntaje?</h2>` +
      `<p class="leyenda"><span class="llave foco">Se puede conversar</span><span class="llave">Contexto</span></p>` +
      `<p class="sub" data-prosa>Los ${PESOS_VISIBLES} mayores, de ${resumen.NumeroVariables}</p>` +
      `<div class="pesos">${filas.join("")}</div>` +
      `<p class="nota" data-prosa>* Sin pensión, deuda ni beca, encuentra ${halladosSin}</p>`,
    "panel panel-denso",
  );
}

/**
 * El titular: lo que encuentra el modelo con las llamadas de la semana, contra la regla simple.
 * @param {object} datos - datos.json.
 * @returns {string} el titular.
 */
function titular(datos) {
  const resumen = datos.consultas.resumen[0];
  if (resumen.MetodoLista !== "modelo") {
    return `El modelo no superó a la regla por ${VENTAJA_PEDIDA} puntos: la lista es de la regla simple`;
  }
  return (
    `Con ${resumen.Capacidad} llamadas, el modelo encuentra ${resumen.HalladosModelo} de ${resumen.Abandonos} abandonos; ` +
    `la regla simple, ${resumen.HalladosRegla}`
  );
}

/**
 * Dibuja la página 2.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado; la página no se filtra.
 * @param {{colores: Record<string, string>}} recursos - los colores.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarModelo(datos, estado, { colores }) {
  return {
    titular: titular(datos),
    contenido:
      dibujarCurva(datos, colores) + dibujarCumple(datos, colores) + dibujarGrupos(datos) + dibujarPesos(datos),
  };
}
