// Propósito : dibuja «¿Cómo leer?», con marcadores numerados sobre la página, un panel lateral con la misma numeración
//             y los mismos títulos, y al final los créditos que piden las licencias de los datos y de las fotos.
// Entradas  : la página activa y las fotos del manifiesto.
// Salidas   : el marcado del overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, pulsador } from "./comun.js";

const ZONA_AYUDA = { x: 1480, y: 0, w: 440, h: 1080 };
const LADO_MARCADOR = 28;
export const CREDITO_DATOS =
  "Datos: Realinho, Vieira Martins, Machado y Baptista (2021), UCI, doi.org/10.24432/C5MC89 (CC BY 4.0).";
// Las licencias que piden nombrar al autor, con el nombre que se muestra. El mosaico hereda la más estricta de sus
// fotos.
const LICENCIAS_CON_AUTOR = { "by 2.0": "CC BY 2.0", "by-sa 2.0": "CC BY-SA 2.0" };
const ID_MOSAICO = "todas";
// Cada entrada lleva el punto donde se dibuja su marcador, en el margen izquierdo de lo que explica.
export const AYUDA = {
  p1: {
    entradas: [
      {
        x: 112,
        y: 178,
        titulo: "Alumnos por riesgo",
        texto:
          "Están los 885, del mayor riesgo a la izquierda al menor a la derecha. Los encendidos son el 15 % de mayor " +
          "riesgo: las 133 llamadas que alcanzan en la semana. Al filtrar, los demás se apagan sin moverse.",
      },
      {
        x: 112,
        y: 420,
        titulo: "Llamadas por carrera",
        texto:
          "Cuántos de sus alumnos hay que llamar. Un clic en la foto filtra la página. Otro clic, o la foto de todas, " +
          "la limpia. Filtrar no reparte las llamadas de nuevo: muestra cuántas de las 133 le tocan.",
      },
      {
        x: 512,
        y: 420,
        titulo: "Temas de la llamada",
        texto:
          "Cada alumno está en un solo tema, según lo que más sube su riesgo. Un clic en un tema deja encendidos sus " +
          "puntos y solo sus alumnos en la lista. Para verlo dentro de una carrera, elígela en el filtro Carrera: un " +
          "clic en una foto suelta el tema. Con Ctrl, el clic en un tema conserva la foto.",
      },
      {
        x: 872,
        y: 420,
        titulo: "Lista de llamadas",
        texto:
          "Un riesgo de 97 % quiere decir que, de cada 100 alumnos así, unos 97 abandonan. Primero va lo que se puede " +
          "conversar. Al final, lo que explica el riesgo y no se puede cambiar en una llamada.",
      },
    ],
    cierre: {
      titulo: "Resultado real",
      texto:
        "La lista se arma al cierre del primer semestre, cuando todavía no se sabe quién abandonará. El resultado real " +
        "solo se usa en la página 2, para medir al modelo.",
    },
  },
  p2: {
    entradas: [
      {
        x: 112,
        y: 190,
        titulo: "Abandonos encontrados por método",
        texto:
          "Hay un punto por cada abandono. Los encendidos son cuántos encuentra cada método con 133 llamadas. La regla " +
          "simple marca a quien aprobó menos de la mitad de sus unidades o no tiene la pensión al día.",
      },
      {
        x: 1056,
        y: 190,
        titulo: "Abandonos encontrados según llamadas",
        texto:
          "Hacia la derecha se llama a más alumnos y hacia arriba se encuentran más abandonos. Cuanto antes sube la " +
          "línea, mejor ordena el método.",
      },
      {
        x: 112,
        y: 560,
        titulo: "Riesgo estimado vs abandono real",
        texto:
          "Los alumnos se juntan en 10 grupos por riesgo. Un punto sobre la línea: abandonó la parte que el modelo " +
          "dijo. Con unos 89 alumnos por grupo, un desvío de 10 puntos puede ser azar.",
      },
      {
        x: 640,
        y: 560,
        titulo: "Abandonos encontrados por grupo",
        texto:
          "De los abandonos de cada grupo, cuántos están entre los 133. En color, el grupo con más abandonos por " +
          "encontrar para llegar al ritmo del total. En la lista entran primero los de mayor riesgo.",
      },
      {
        x: 1264,
        y: 560,
        titulo: "Datos con más peso en el puntaje",
        texto:
          "Cuánto mueve cada dato el puntaje. De la pensión, la deuda y la beca no se sabe cuándo se midieron. Por " +
          "eso se probó el modelo sin ellas: encuentra 120 abandonos en vez de 126.",
      },
    ],
    cierre: {
      titulo: "Alumnos de la medición",
      texto:
        "El modelo aprendió con 3,539 alumnos y se mide con otros 885 que nunca vio. Esta página los usa a todos y no " +
        "cambia con los filtros de la lista.",
    },
  },
};
/**
 * Une nombres en una enumeración.
 * @param {string[]} nombres - los nombres.
 * @returns {string} «a, b y c».
 */
function enumerar(nombres) {
  return nombres.length > 1 ? `${nombres.slice(0, -1).join(", ")} y ${nombres.at(-1)}` : nombres.join("");
}

/**
 * Los créditos de las fotos cuya licencia pide nombrar al autor; el detalle está en fotos/CREDITOS.md.
 * @param {object[]} fotos - las fotos del manifiesto.
 * @returns {string} el texto.
 */
export function nombrarAutores(fotos) {
  const partes = Object.entries(LICENCIAS_CON_AUTOR).map(([licencia, nombre]) => {
    const autores = fotos
      .filter((foto) => foto.licencia === licencia && foto.id !== ID_MOSAICO)
      .map((foto) => foto.credito.split(", de ").pop());
    return `${enumerar(autores)} (${nombre})`;
  });
  const mosaico = fotos.find((foto) => foto.id === ID_MOSAICO);
  return `Fotos: ${partes.join(", ")}. El mosaico, ${LICENCIAS_CON_AUTOR[mosaico.licencia]}.`;
}

/**
 * Dibuja el overlay «¿Cómo leer?» de una página: marcadores sobre sus paneles y el panel lateral que los explica.
 * @param {string} pagina - p1 o p2.
 * @param {object[]} fotos - las fotos del manifiesto.
 * @returns {string} el marcado del overlay.
 */
export function dibujarAyuda(pagina, fotos) {
  const { entradas, cierre } = AYUDA[pagina];
  const marcadores = entradas.map(({ x, y }, indice) =>
    caja(
      { x: x - LADO_MARCADOR / 2, y: y - LADO_MARCADOR / 2, w: LADO_MARCADOR, h: LADO_MARCADOR },
      String(indice + 1),
      "marcador sobre",
    ),
  );
  const explicaciones = entradas.map(
    ({ titulo, texto }, indice) =>
      `<div class="entrada"><span class="marcador">${indice + 1}</span><div><h3>${escapar(titulo)}</h3><p>${escapar(texto)}</p></div></div>`,
  );
  const panel =
    `<div class="cabeza-overlay"><h2>¿Cómo leer?</h2>${pulsador({}, "Cerrar", "cerrar")}</div>` +
    `<p class="suave">Los números coinciden con los de la página.</p>${explicaciones.join("")}` +
    `<div class="entrada cierre"><div><h3>${escapar(cierre.titulo)}</h3><p>${escapar(cierre.texto)}</p></div></div>` +
    `<div class="creditos">${pagina === "p1" ? `<p>${escapar(nombrarAutores(fotos))}</p>` : ""}<p>${CREDITO_DATOS}</p></div>`;
  return marcadores.join("") + caja(ZONA_AYUDA, panel, "overlay lateral");
}
