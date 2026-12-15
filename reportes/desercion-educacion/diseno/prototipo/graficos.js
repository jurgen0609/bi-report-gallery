// Propósito : dibuja lo que comparten los gráficos de línea del prototipo: escalas, ejes y la curva de abandonos
//             encontrados por cada método, que va corta en la página 1 y completa en la página 2.
// Entradas  : las filas de captura de datos.json y los colores de los tokens.
// Salidas   : marcado SVG.

// El modelo va en el color de la marca y sólido; la regla, en discontinua; el azar, en punteada: se leen sin color.
export const METODOS = [
  { clave: "azar", nombre: "al azar", rol: "contexto", raya: "2 5", grosor: 2 },
  { clave: "regla", nombre: "regla simple", rol: "tintaSuave", raya: "8 5", grosor: 2 },
  { clave: "modelo", nombre: "modelo", rol: "principal", raya: "", grosor: 3 },
];
export const PERCENTIL_CAPACIDAD = 15;

/**
 * Las escalas lineales de un gráfico, desde 0.
 * @param {{ancho: number, alto: number, izquierda: number, abajo: number, arriba: number, derecha: number}} marco -
 *   tamaño y márgenes.
 * @param {{x: number, y: number}} maximo - el máximo de cada eje.
 * @returns {{x: function(number): number, y: function(number): number}} valor a píxel.
 */
export function escalas(marco, maximo) {
  const ancho = marco.ancho - marco.izquierda - marco.derecha;
  const alto = marco.alto - marco.arriba - marco.abajo;
  return {
    x: (valor) => Number((marco.izquierda + (valor / maximo.x) * ancho).toFixed(1)),
    y: (valor) => Number((marco.arriba + alto - (valor / maximo.y) * alto).toFixed(1)),
  };
}

/**
 * Los dos ejes, con una línea tenue por marca vertical.
 * @param {{x: function, y: function}} escala - las escalas.
 * @param {{valor: number, texto: string}[]} marcasX - marcas del eje horizontal.
 * @param {{valor: number, texto: string}[]} marcasY - marcas del eje vertical.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
export function ejes(escala, marcasX, marcasY, colores) {
  const izquierda = escala.x(0);
  const derecha = escala.x(marcasX.at(-1).valor);
  const lineas = marcasY.map(
    ({ valor, texto }) =>
      `<line x1="${izquierda}" x2="${derecha}" y1="${escala.y(valor)}" y2="${escala.y(valor)}" stroke="${colores.borde}"/>` +
      `<text x="${izquierda - 10}" y="${escala.y(valor) + 4}" text-anchor="end" class="eje">${texto}</text>`,
  );
  const rotulos = marcasX.map(
    ({ valor, texto }) =>
      `<text x="${escala.x(valor)}" y="${escala.y(0) + 20}" text-anchor="middle" class="eje">${texto}</text>`,
  );
  return lineas.concat(rotulos).join("");
}

/**
 * La fila de un método con las llamadas que caben en la semana.
 * @param {object} datos - datos.json.
 * @param {string} metodo - modelo, regla o azar.
 * @returns {object} la fila de captura.
 */
export function enCapacidad(datos, metodo) {
  return datos.consultas.captura.find((fila) => fila.Metodo === metodo && fila.Percentil === PERCENTIL_CAPACIDAD);
}

/**
 * Las curvas de los 3 métodos: abandonos encontrados según cuántos alumnos se llamen, con la capacidad marcada.
 * @param {object} datos - datos.json.
 * @param {{x: function, y: function}} escala - las escalas.
 * @param {{llamadas: number, abandonos: number}} limite - hasta dónde llega cada eje.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado SVG.
 */
export function curvas(datos, escala, limite, colores) {
  const xCapacidad = escala.x(datos.consultas.resumen[0].Capacidad);
  const linea = `<line x1="${xCapacidad}" x2="${xCapacidad}" y1="${escala.y(limite.abandonos)}" y2="${escala.y(0)}" stroke="${colores.contexto}"/>`;
  const trazos = METODOS.map((metodo) => {
    const puntos = datos.consultas.captura
      .filter((fila) => fila.Metodo === metodo.clave && fila.Contactados <= limite.llamadas)
      .map((fila) => `${escala.x(fila.Contactados)},${escala.y(fila.Hallados)}`);
    const raya = metodo.raya ? ` stroke-dasharray="${metodo.raya}"` : "";
    return (
      `<polyline points="${escala.x(0)},${escala.y(0)} ${puntos.join(" ")}" fill="none" stroke="${colores[metodo.rol]}" ` +
      `stroke-width="${metodo.grosor}" stroke-linejoin="round"${raya}/>` +
      `<circle cx="${xCapacidad}" cy="${escala.y(enCapacidad(datos, metodo.clave).Hallados)}" r="${metodo.grosor + 2}" ` +
      `fill="${colores[metodo.rol]}" stroke="${colores.panel}" stroke-width="2"/>`
    );
  });
  return linea + trazos.join("");
}
