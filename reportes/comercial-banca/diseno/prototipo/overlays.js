// Propósito : dibuja «¿Cómo leer?», con marcadores numerados sobre la página y un panel a la derecha con la misma
//             numeración, los mismos títulos y los créditos de las fotos al final.
// Entradas  : la página activa y fotos/fotos.json.
// Salidas   : el marcado del overlay en coordenadas del lienzo de 1920x1080.

import { FECHA_CORTE, caja, escapar } from "./comun.js";

export const ZONA_PANEL_AYUDA = { x: 1520, y: 0, w: 400, h: 1080 };
export const LADO_MARCADOR = 28;
export const TEXTO_GUIA = "Los números coinciden con los marcadores sobre la página.";
const LICENCIA_CON_AUTOR = "by 2.0";
const ENTRADA_FILTROS = {
  bloque: { x: 224, y: 288 },
  titulo: "Filtros",
  texto:
    "Año y Mes eligen la última semana cerrada de ese mes. Zona y Agencia valen en las 2 páginas. Restablecer " +
    "filtros vuelve a la vista inicial.",
};
// Cada entrada lleva el bloque sobre el que va su marcador: su esquina superior izquierda.
export const AYUDA = {
  p1: {
    entradas: [
      {
        bloque: { x: 272, y: 120 },
        titulo: "Indicadores",
        texto:
          "La cifra es de la semana elegida o de su mes a la fecha. La línea muestra las 12 semanas hasta ella y la " +
          "punteada, la meta. El chip compara con el año pasado: ▲ si mejora y ▼ si empeora.",
      },
      {
        bloque: { x: 272, y: 342 },
        titulo: "Desembolsos por producto",
        texto:
          "Un clic en una foto filtra la página por ese producto y otro clic lo quita. La barra es su avance y la " +
          "marca punteada, su meta.",
      },
      {
        bloque: { x: 272, y: 592 },
        titulo: "Brecha vs meta",
        texto:
          "Los millones que faltaron o sobraron, de la zona más atrasada a la más adelantada. En color, las que " +
          "nombra el titular. Con una zona elegida muestra sus agencias, por lo que les falta en el mes.",
      },
      {
        bloque: { x: 272, y: 890 },
        titulo: "Llamadas del lunes",
        texto:
          "Los 2 cruces de zona y producto a los que más les faltó, dentro de los filtros. Cada cuadro es una semana, " +
          "de la más antigua a la elegida: en color si quedó bajo su meta.",
      },
      {
        bloque: { x: 1090, y: 592 },
        titulo: "Avance de las solicitudes",
        texto:
          `Las recibidas en la semana y dónde estaban al ${FECHA_CORTE}. Si menos del 80 % tiene respuesta, las ` +
          "tasas van en gris y no se comparan: todavía pueden cambiar.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Desembolsos y solicitudes",
      texto:
        "Los indicadores cuentan lo desembolsado en la semana. Las solicitudes cuentan las recibidas en la semana, " +
        "aunque se desembolsen después. Por eso no coinciden.",
    },
  },
  p2: {
    entradas: [
      {
        bloque: { x: 272, y: 120 },
        titulo: "Desembolsos semanales vs meta",
        texto:
          "Cada columna es una semana, con su avance encima. La semana elegida va sobre un fondo gris y la que está " +
          "en curso, rayada y con su meta hasta el corte. El selector de producto cambia solo este gráfico.",
      },
      {
        bloque: { x: 272, y: 572 },
        titulo: "Colocaciones y ejecutivos",
        texto:
          "Sin agencia, las colocaciones de cada zona a fin de setiembre vs su meta. Con una agencia, sus ejecutivos " +
          "vs la mediana de los de su cartera y zona. Un triángulo marca un valor fuera de la escala.",
      },
      {
        bloque: { x: 1499, y: 572 },
        titulo: "Tiempo de respuesta por producto",
        texto:
          "Qué parte de las solicitudes de la semana se respondió dentro del plazo de su producto. En gris, los " +
          "productos con menos del 80 % de respuestas. Es de toda la red: la zona no lo cambia.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Meta por ejecutivo",
      texto: "El plan llega hasta la agencia y el producto. Por eso cada ejecutivo se compara con sus pares.",
    },
  },
};

/**
 * Los autores de las fotos cuya licencia pide nombrarlos; el detalle está en fotos/CREDITOS.md.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {string} el texto.
 */
export function nombrarAutores(fotos) {
  const autores = fotos.fotos
    .filter((foto) => foto.licencia === LICENCIA_CON_AUTOR)
    .map((foto) => foto.credito.split(", de ").pop());
  return `Fotos: ${autores.slice(0, -1).join(", ")} y ${autores[autores.length - 1]} (CC ${LICENCIA_CON_AUTOR.toUpperCase()}).`;
}

/**
 * Dibuja «¿Cómo leer?»: los marcadores sobre cada bloque y el panel con la misma numeración.
 * @param {string} pagina - p1 o p2.
 * @param {object} fotos - fotos/fotos.json.
 * @returns {string} el marcado del overlay, sin el velo.
 */
export function dibujarComoLeer(pagina, fotos) {
  const { entradas, cierre } = AYUDA[pagina];
  const marcadores = entradas
    .map(({ bloque }, indice) =>
      caja(
        { x: bloque.x - LADO_MARCADOR / 2, y: bloque.y - LADO_MARCADOR / 2, w: LADO_MARCADOR, h: LADO_MARCADOR },
        String(indice + 1),
        "marcador sobre",
      ),
    )
    .join("");
  const lista = entradas
    .map(
      ({ titulo, texto }, indice) =>
        `<div class="entrada"><span class="marcador">${indice + 1}</span><div><b>${escapar(titulo)}</b>` +
        `<p>${escapar(texto)}</p></div></div>`,
    )
    .join("");
  const contenido =
    '<div class="cabeza-overlay"><h2>¿Cómo leer?</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>' +
    `<p class="etq guia">${TEXTO_GUIA}</p>` +
    `${lista}<div class="entrada cierre"><div><b>${escapar(cierre.titulo)}</b><p>${escapar(cierre.texto)}</p></div></div>` +
    (pagina === "p1" ? `<p class="etq creditos">${escapar(nombrarAutores(fotos))}</p>` : "");
  return marcadores + caja(ZONA_PANEL_AYUDA, contenido, "overlay lateral");
}
