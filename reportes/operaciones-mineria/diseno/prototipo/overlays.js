// Propósito : dibuja «¿Cómo leer?», con marcadores numerados sobre la página y un panel lateral con la misma numeración y
//             los mismos títulos.
// Entradas  : la página activa, las reglas de datos.json y los colores de los tokens.
// Salidas   : el marcado del overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, marcaPrioridad } from "./comun.js";

const ZONA_AYUDA = { x: 1480, y: 0, w: 440, h: 1080 };
const LADO_MARCADOR = 32;
const LADO_MARCA = 20;
// Cada entrada lleva el punto donde se dibuja su marcador, sobre la esquina de lo que explica.
const AYUDA = {
  p1: {
    entradas: [
      {
        x: 120,
        y: 112,
        titulo: "Toneladas al corte",
        texto:
          "Una tonelada cuenta en la hora en que se descarga. El plan al corte suma el de las horas ya cerradas. Lo que " +
          "pasa después de la hora de corte queda fuera.",
      },
      {
        x: 572,
        y: 112,
        titulo: "Avance vs plan",
        texto:
          "La barra es lo movido y el tramo rayado, lo que separa al turno de su plan al corte. El ritmo requerido, a la " +
          "derecha, reparte entre las horas que quedan lo que falta para el plan del turno.",
      },
      {
        x: 120,
        y: 328,
        titulo: "Variación por pala vs plan",
        texto:
          "Se lee de arriba abajo: parte del plan, cada pala suma o resta y termina en el real. La primera es la que más " +
          "pierde. Las toneladas de un camión ya están en las de su pala, así que sus desvíos no se suman.",
      },
      {
        x: 120,
        y: 700,
        titulo: "Avisos por prioridad",
        texto: "Un aviso aparece solo si se cumple una de estas reglas en el minuto del corte:",
        reglas: true,
      },
      {
        x: 1264,
        y: 700,
        titulo: "Camiones produciendo",
        texto: "Un ícono por camión de la flota. Los de solo contorno están en cola, detenidos o en taller.",
      },
    ],
    cierre: {
      titulo: "Casos normales",
      texto:
        "En la primera hora casi nadie ha descargado todavía. La última hora tiene menos plan por el cambio de turno, y " +
        "el turno suele cerrar sobre él. Un mantenimiento que termina con el turno da aviso en la última hora.",
    },
  },
  p2: {
    entradas: [
      {
        x: 558,
        y: 112,
        titulo: "Disponibilidad, uso y espera",
        texto:
          "Siguen la guía de GMG (2020) y se miden en los camiones, hasta el corte. La disponibilidad es la parte del " +
          "tiempo programado en que el camión está disponible, el uso es la parte de ese tiempo en que opera, y la " +
          "eficiencia, la parte de la operación en que trabaja. Como no tienen plan, se comparan con los otros turnos de " +
          "la misma letra. La espera es la del camión que más lleva en cola.",
      },
      {
        x: 120,
        y: 232,
        titulo: "Desvío por equipo vs plan",
        texto:
          "Del más atrasado al más adelantado. El plan de una pala es su plan horario. El de un camión reparte el de la " +
          "mina entre los camiones programados, así que los desvíos de palas y camiones no se suman. El ciclo medio usa " +
          "las vueltas completas.",
      },
      {
        x: 1248,
        y: 232,
        titulo: "Toneladas por hora y eventos",
        texto:
          "Cada trazo va del plan de la hora a lo que se movió: en cobre si quedó abajo. Los eventos usan el mismo eje, " +
          "así se ve cuáles coinciden. Coincidir no prueba que sean la causa. La franja marca un evento de más de 3 " +
          "equipos, y el tramo gris al final de una barra, lo que falta hasta su fin previsto.",
      },
    ],
    cierre: {
      titulo: "Eventos en curso",
      texto: "Un evento abierto llega hasta la hora de corte. Su duración final todavía no se conoce.",
    },
  },
};

/**
 * Las reglas de los avisos, cada una con la marca de su prioridad.
 * @param {object[]} reglas - la consulta reglas.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado de la lista.
 */
function listarReglas(reglas, colores) {
  const lineas = reglas.map(
    (regla) =>
      `<li>${marcaPrioridad(regla.Prioridad, LADO_MARCA, colores)}<span>${escapar(regla.Condicion)}</span></li>`,
  );
  return `<ul class="reglas">${lineas.join("")}</ul>`;
}

/**
 * Dibuja el overlay «¿Cómo leer?» de una página.
 * @param {string} pagina - la clave de la página, p1 o p2.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarAyuda(pagina, datos, colores) {
  const { entradas, cierre } = AYUDA[pagina];
  const marcadores = entradas.map(({ x, y }, indice) =>
    caja({ x, y, w: LADO_MARCADOR, h: LADO_MARCADOR }, String(indice + 1), "marcador sobre"),
  );
  const explicaciones = entradas.map(
    ({ titulo, texto, reglas }, indice) =>
      `<div class="entrada"><span class="marcador">${indice + 1}</span><div><h3>${escapar(titulo)}</h3>` +
      `<p>${escapar(texto)}</p>${reglas ? listarReglas(datos.consultas.reglas, colores) : ""}</div></div>`,
  );
  const panel =
    `<div class="cabeza-overlay"><h2>¿Cómo leer?</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    explicaciones.join("") +
    `<div class="entrada cierre"><div><h3>${escapar(cierre.titulo)}</h3><p>${escapar(cierre.texto)}</p></div></div>`;
  return marcadores.join("") + caja(ZONA_AYUDA, panel, "overlay lateral");
}
