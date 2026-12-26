// Propósito : dibuja «¿Cómo leer?», con marcadores numerados sobre la página y un panel a la derecha con la misma
//             numeración.
// Entradas  : la página activa.
// Salidas   : el marcado del overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar } from "./comun.js";

const ZONA_PANEL = { x: 1480, y: 0, w: 440, h: 1080 };
const LADO_MARCADOR = 28;
const CORRIMIENTO = { x: 6, y: 4 };
const GUIA = "Los números coinciden con los marcadores sobre la página.";
const ENTRADA_FILTROS = {
  bloque: { x: 90, y: 96 },
  titulo: "Filtros y período",
  texto:
    "Los 4 filtros valen en las 2 páginas. El mes elegido cierra una ventana de 12 meses, y todo se compara con la " +
    "misma ventana un año antes. «Restablecer filtros» vuelve a setiembre de 2026, con todo el personal.",
};
// Cada entrada lleva la esquina superior izquierda de su bloque: ahí va su marcador, corrido hacia afuera para no tapar
// el título. Los textos no citan cifras que cambien con el filtro.
const AYUDA = {
  p1: {
    entradas: [
      {
        bloque: { x: 112, y: 128 },
        titulo: "Indicadores clave",
        texto:
          "La rotación divide las salidas de 12 meses entre el promedio de personas de esos 12 cierres. La línea punteada " +
          "es el tope del hospital. El signo rojo dice que la cifra empeora y el visto verde, que mejora.",
      },
      {
        bloque: { x: 496, y: 128 },
        titulo: "Salidas por servicio",
        texto:
          "El punto vacío es el año pasado y el lleno, el actual. Primero van, hasta 3, los que más suben " +
          "con 10 salidas o más. Su acción sale de lo que más se repite al salir. El resto sigue por su cambio. Un clic " +
          "en una fila filtra las 2 páginas y otro la quita.",
      },
      {
        bloque: { x: 1196, y: 454 },
        titulo: "Motivos de salida",
        texto:
          "Es lo que cada persona declara al irse, no una causa probada. Con menos de 10 salidas no se muestra, para no " +
          "señalar a nadie.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Costo estimado",
      texto:
        "Suma la selección, el sobretiempo mientras la plaza está vacía y la inducción de quien llega. Es una estimación " +
        "por grupo, no un gasto registrado.",
    },
  },
  p2: {
    entradas: [
      {
        bloque: { x: 112, y: 128 },
        titulo: "Permanencia del personal nuevo",
        texto:
          "Sigue a quienes ingresaron hace 12 meses o más, para que todos hayan tenido el mismo tiempo. Con menos de 20 " +
          "ingresos se dibuja una marca por persona, porque una sola movería mucho el porcentaje.",
      },
      {
        bloque: { x: 1316, y: 128 },
        titulo: "Reemplazo de personal",
        texto:
          "Una plaza se abre el día de la salida o de la ampliación y se cierra con el ingreso. Los contratos por vencer " +
          "son los de personas que siguen en el hospital.",
      },
      {
        bloque: { x: 112, y: 592 },
        titulo: "Salidas, plazas y contratos por servicio",
        texto:
          "Más color, más salidas. La raya en los días marca el estándar. Un servicio con menos de 10 plazas cubiertas " +
          "muestra cuántas fueron, sin promedio. Un clic en una fila filtra las 2 páginas.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Grupo actual y grupo anterior",
      texto:
        "El grupo actual ingresó durante los 12 meses que terminaron un año antes del mes elegido. El anterior, en los 12 " +
        "previos a esos.",
    },
  },
};

/**
 * Dibuja «¿Cómo leer?»: los marcadores sobre cada bloque y el panel con la misma numeración.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado del overlay, sin el velo.
 */
export function dibujarComoLeer(pagina) {
  const { entradas, cierre } = AYUDA[pagina];
  const marcadores = entradas
    .map(({ bloque }, indice) =>
      caja(
        {
          x: bloque.x - LADO_MARCADOR / 2 - CORRIMIENTO.x,
          y: bloque.y - LADO_MARCADOR / 2 - CORRIMIENTO.y,
          w: LADO_MARCADOR,
          h: LADO_MARCADOR,
        },
        String(indice + 1),
        "marcador sobre",
      ),
    )
    .join("");
  const lista = entradas
    .map(
      (entrada, indice) =>
        `<div class="entrada"><span class="marcador">${indice + 1}</span><div><b>${escapar(entrada.titulo)}</b>` +
        `<p>${escapar(entrada.texto)}</p></div></div>`,
    )
    .join("");
  const contenido =
    '<div class="cabeza-overlay"><h2>¿Cómo leer esta página?</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>' +
    `<p class="guia">${GUIA}</p>${lista}` +
    `<div class="entrada cierre"><div><b>${escapar(cierre.titulo)}</b><p>${escapar(cierre.texto)}</p></div></div>`;
  return marcadores + caja(ZONA_PANEL, contenido, "overlay lateral");
}
