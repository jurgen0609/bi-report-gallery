// Propósito : dibuja «¿Cómo leer?», con marcadores numerados sobre la página y un panel a la derecha con la misma
//             numeración; en la página de las fotos, el panel cierra con sus autores.
// Entradas  : la página activa y fotos/fotos.json.
// Salidas   : el marcado del overlay, en coordenadas del lienzo de 1920x1080.

import { ANIO, caja, escapar } from "./comun.js";

export const ZONA_PANEL_AYUDA = { x: 1480, y: 0, w: 440, h: 1080 };
const LICENCIA_CON_AUTOR = "by 2.0";
const PAGINA_CON_FOTOS = "p2";
export const LADO_MARCADOR = 28;
export const TEXTO_GUIA = "Los números coinciden con los marcadores sobre la página.";
const ENTRADA_FILTROS = {
  bloque: { x: 112, y: 96 },
  titulo: "Filtros y período",
  texto:
    "El mes cambia las 2 páginas: los flujos se suman desde enero y los saldos son los del cierre. La línea junto a " +
    "los filtros dice qué período se muestra. «Restablecer filtros» vuelve a setiembre y quita el producto.",
};
// Cada entrada lleva la esquina superior izquierda de su bloque: ahí va su marcador. Los textos no citan cifras que
// cambien con el filtro.
export const AYUDA = {
  p1: {
    entradas: [
      {
        bloque: { x: 136, y: 128 },
        titulo: "Variación de utilidad neta vs plan",
        texto:
          "Empieza en la utilidad del plan, suma o resta cada palanca y termina en la real. Lo verde suma y lo rojo " +
          "resta. El eje no parte de cero porque las palancas no se verían, y la marca de corte lo recuerda.",
      },
      {
        bloque: { x: 136, y: 812 },
        titulo: "Lecturas A, B y C",
        texto:
          "Cada letra lleva a la explicación de su barra. La frase nombra al producto o rubro que más pesa en " +
          "millones de soles. Al pasar el mouse se ve el desglose, y el enlace abre su detalle en la otra página.",
      },
      {
        bloque: { x: 1309, y: 128 },
        titulo: "Indicadores clave",
        texto:
          "El visto verde dice que la cifra mejora y el signo rojo, que empeora. En la morosidad y en el gasto sobre " +
          "ingresos, bajar es mejorar. Bajo cada porcentaje están sus 2 partes, para ver cuál lo movió.",
      },
      {
        bloque: { x: 1309, y: 640 },
        titulo: `Proyección de cierre ${ANIO}`,
        texto:
          "El banco publica su proyección al cierre de setiembre. En los meses anteriores, el cierre suma el real y " +
          "el plan de los meses que faltan. Debajo se compara la utilidad por mes: la reciente, la requerida " +
          "para cumplir el plan del año y la prevista.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Diferencias entre cifras",
      texto:
        "Los gastos pueden restar mientras el gasto sobre ingresos mejora, porque los ingresos crecieron más. El " +
        "volumen usa el saldo promedio del año y las colocaciones, el saldo de fin de mes.",
    },
  },
  p2: {
    entradas: [
      {
        bloque: { x: 136, y: 128 },
        titulo: "Estado de resultados",
        texto:
          "Los gastos van en negativo. Una barra a la derecha suma a la utilidad y una a la izquierda le resta. Las " +
          "2 columnas de barras usan la misma escala.",
      },
      {
        bloque: { x: 136, y: 708 },
        titulo: "Utilidad neta mensual",
        texto:
          "Bajo cada mes está su diferencia con el plan. La ventaja acumulada suma esas diferencias desde enero: si " +
          "baja de un mes a otro, se perdió parte de lo ganado. En gris, la proyección.",
      },
      {
        bloque: { x: 1309, y: 128 },
        titulo: "Colocaciones por producto",
        texto:
          "Un clic en una foto filtra el estado de resultados y los meses, y resalta el producto en la cartera. Otro " +
          "clic lo quita. La página Resultados siempre es del banco.",
      },
      {
        bloque: { x: 1309, y: 462 },
        titulo: "Morosidad, desembolsos y cobertura",
        texto:
          "La frase bajo cada título nombra al producto que más pesa en millones de soles, aunque otro tenga peor " +
          "porcentaje. En la morosidad conviene no pasar el contorno. En los desembolsos, llegar a él.",
      },
      ENTRADA_FILTROS,
    ],
    cierre: {
      titulo: "Contribución y utilidad",
      texto:
        "Los gastos centrales, los otros ingresos y el impuesto son de todo el banco, así que no se reparten. Las 3 " +
        "últimas líneas de la tabla muestran cómo se llega de la contribución a la utilidad.",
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
      (entrada, indice) =>
        `<div class="entrada"><span class="marcador">${indice + 1}</span><div><b>${escapar(entrada.titulo)}</b>` +
        `<p>${escapar(entrada.texto)}</p></div></div>`,
    )
    .join("");
  const contenido =
    `<div class="cabeza-overlay"><h2>¿Cómo leer esta página?</h2><a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    `<p class="guia">${TEXTO_GUIA}</p>${lista}` +
    `<div class="entrada cierre"><div><b>${escapar(cierre.titulo)}</b><p>${escapar(cierre.texto)}</p></div></div>` +
    (pagina === PAGINA_CON_FOTOS ? `<p class="autores">${escapar(nombrarAutores(fotos))}</p>` : "");
  return marcadores + caja(ZONA_PANEL_AYUDA, contenido, "overlay lateral");
}
