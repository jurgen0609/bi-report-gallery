// Propósito : dibuja la página 1, «Lista de acción»: la fila de fotos que filtra por carrera, la lista en orden de
//             riesgo, cuántos llamar, cuánto más encuentra el modelo que la regla y por qué está cada alumno en la
//             lista. No muestra quién abandonó (D12).
// Entradas  : datos.json, el estado (carrera, turno y razón elegidos), las fotos y los colores de los tokens.
// Salidas   : el titular y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import {
  barra,
  caja,
  escapar,
  formatear,
  iniciarMayuscula,
  porcentaje,
  pulsador,
  razonCorta,
  textoProbabilidad,
  ventaja,
} from "./comun.js";
import { SIN_FILTROS, VIA_FOTO, VIA_RIEL, razonesFrecuentes, recortar, sumarCarreras, tieneRazon } from "./estado.js";
import { curvas, ejes, enCapacidad, escalas } from "./graficos.js";

const ZONAS = {
  fotos: { x: 296, y: 120, w: 296, h: 200 },
  cifra: { x: 296, y: 344, w: 376, h: 148 },
  curva: { x: 296, y: 516, w: 376, h: 216 },
  razones: { x: 296, y: 756, w: 376, h: 276 },
  lista: { x: 696, y: 344, w: 1176, h: 688 },
};
const PASO_FOTOS = 320;
const CARRERAS_EN_FILA = 4;
const FOTO_TODAS = "Todas";
const FOTO_OTRAS = "Otras carreras";
const LARGO_TITULAR = 90;
// Umbral que el modelo tenía que superar sobre la regla para usarse (D4), en puntos.
const VENTAJA_PEDIDA = 5;
const RAZONES_POR_GRUPO = { conversar: 5, contexto: 3 };
const GRAFICO = { ancho: 340, alto: 130, izquierda: 0, abajo: 24, arriba: 8, derecha: 0 };
const LIMITE_CURVA = { llamadas: 222, abandonos: 190 };

/**
 * El titular: cuántos llamar y la razón más común que se puede conversar en la llamada. Si no entra, queda el sujeto.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el titular, de 90 caracteres o menos.
 */
function titular(datos, estado, { aLlamar, alcance }) {
  if (!aLlamar.length) {
    return `Ningún alumno a llamar ${alcance || "esta semana"}`;
  }
  const sujeto = `${aLlamar.length} ${aLlamar.length === 1 ? "alumno" : "alumnos"} a llamar ${alcance || "esta semana"}`;
  const razon = razonesFrecuentes(datos, estado).find((fila) => fila.Atendible);
  if (!razon) {
    return sujeto;
  }
  const texto = razonCorta(datos, razon.Variable);
  const parte = razon.Alumnos === aLlamar.length ? "todos " : `${razon.Alumnos} `;
  const union = aLlamar.length === 1 ? ", " : `; ${parte}`;
  const completo = `${sujeto}${union}${texto.startsWith("sin ") ? "" : "con "}${texto}`;
  return completo.length <= LARGO_TITULAR ? completo : sujeto;
}

// Fila de fotos

/**
 * Las tarjetas que muestra la fila: todas las carreras y las 4 con más alumnos a llamar. Con una carrera elegida en
 * el riel, todas y esa.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @returns {{Carrera: string, Alumnos: number, ALlamar: number}[]} las tarjetas, con Carrera vacía en la de todas.
 */
export function tarjetasCarrera(datos, estado) {
  const carreras = sumarCarreras(datos, estado.turno);
  const todas = carreras.reduce(
    (suma, fila) => ({ ...suma, Alumnos: suma.Alumnos + fila.Alumnos, ALlamar: suma.ALlamar + fila.ALlamar }),
    { Carrera: "", Alumnos: 0, ALlamar: 0 },
  );
  const visibles =
    estado.via === VIA_RIEL
      ? carreras.filter((fila) => fila.Carrera === estado.carrera)
      : carreras.slice(0, CARRERAS_EN_FILA);
  return [todas, ...visibles];
}

/**
 * La fila de tarjetas con foto. Un clic en una carrera filtra la página; en la elegida o en la de todas, la limpia.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {Map<string, string>} fotos - la imagen de cada categoría.
 * @returns {string} el marcado de las tarjetas.
 */
function dibujarFotos(datos, estado, fotos) {
  const tarjetas = tarjetasCarrera(datos, estado);
  const tasas = tarjetas.slice(1).map((fila) => fila.ALlamar / fila.Alumnos);
  const mayor = tasas.length > 1 ? Math.max(...tasas) : null;
  return tarjetas
    .map((fila, indice) => {
      const tasa = fila.ALlamar / fila.Alumnos;
      const esElegida = fila.Carrera === estado.carrera;
      const esMayor = Boolean(fila.Carrera) && tasa === mayor;
      const foto = fotos.get(fila.Carrera || FOTO_TODAS) ?? fotos.get(FOTO_OTRAS);
      const nota = esMayor
        ? `<b class="destaca">${porcentaje(tasa)}, la más alta de la fila</b>`
        : `${porcentaje(tasa)} de sus alumnos`;
      const contenido =
        `<img src="${foto}" alt=""><span class="cuerpo-foto">` +
        `<span class="nombre-foto"><span class="vigilar">${escapar(fila.Carrera || "Todas las carreras")}</span><i class="casilla"></i></span>` +
        `<span class="valor-foto"><b>${fila.ALlamar}</b> a llamar de ${formatear(fila.Alumnos, 0)}</span>` +
        `${barra(tasa, esMayor || esElegida)}<span class="nota-foto">${nota}</span></span>`;
      const cambio = fila.Carrera && !esElegida ? { carrera: fila.Carrera, via: VIA_FOTO } : SIN_FILTROS;
      const zona = { ...ZONAS.fotos, x: ZONAS.fotos.x + indice * PASO_FOTOS };
      return caja(zona, pulsador(cambio, contenido, "foto", esElegida));
    })
    .join("");
}

// Columna izquierda

/**
 * Cuántos llamar esta semana y cuántos abandonos se esperan entre ellos.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el marcado del panel.
 */
function dibujarCifra({ filas, aLlamar, esperado, alcance }) {
  const parte = alcance
    ? `de sus ${formatear(filas.length, 0)} alumnos`
    : `de ${formatear(filas.length, 0)} alumnos, el 15 % de mayor riesgo`;
  return caja(
    ZONAS.cifra,
    `<h2>A llamar esta semana</h2><p class="linea-cifra"><b class="cifra">${aLlamar.length}</b> ${parte}</p>` +
      `${barra(filas.length ? aLlamar.length / filas.length : 0, true)}` +
      `<p class="pie-cifra">Abandonos esperados entre ellos: <b>${formatear(esperado, 1)}</b></p>`,
    "panel",
  );
}

/**
 * La curva corta: lo que encuentra cada método con las llamadas de la semana. Mide a todos los alumnos, así que lo
 * dice cuando hay algo elegido.
 * @param {object} datos - datos.json.
 * @param {object} recorte - el recorte de lo elegido.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del panel.
 */
function dibujarCurva(datos, { resumen, alcance }, colores) {
  const escala = escalas(GRAFICO, { x: LIMITE_CURVA.llamadas, y: LIMITE_CURVA.abandonos });
  const x = escala.x(resumen.Capacidad);
  const y = (metodo) => escala.y(enCapacidad(datos, metodo).Hallados);
  const rotulos =
    `<text x="${x - 10}" y="${y("modelo") - 6}" text-anchor="end" class="rotulo-modelo">modelo ${resumen.HalladosModelo}</text>` +
    `<text x="${x + 10}" y="${y("regla") + 16}" class="rotulo-regla">regla simple ${resumen.HalladosRegla}</text>` +
    `<text x="${GRAFICO.ancho}" y="${escala.y(0) - 8}" text-anchor="end" class="eje">al azar</text>`;
  const marcas = [
    { valor: 0, texto: "" },
    { valor: resumen.Capacidad, texto: `${resumen.Capacidad} llamadas` },
    { valor: LIMITE_CURVA.llamadas, texto: "" },
  ];
  const nota = alcance
    ? "Mide a todos los alumnos: no cambia con los filtros."
    : `El modelo se eligió por ${ventaja(datos, "media de validación")} puntos de ventaja; se pedían ${VENTAJA_PEDIDA}.`;
  return caja(
    ZONAS.curva,
    `<h2>Abandonos que encuentra cada método</h2><svg width="${GRAFICO.ancho}" height="${GRAFICO.alto}" role="img" ` +
      `aria-label="Con ${resumen.Capacidad} llamadas, el modelo encuentra ${resumen.HalladosModelo} abandonos y la regla simple, ${resumen.HalladosRegla}">` +
      `${ejes(escala, marcas, [{ valor: 0, texto: "" }], colores)}${curvas(datos, escala, LIMITE_CURVA, colores)}${rotulos}</svg>` +
      `<p class="nota" data-prosa>${nota}</p>`,
    "panel",
  );
}

/**
 * Las razones más frecuentes entre los alumnos a llamar. Un clic en una razón filtra solo la lista.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el marcado del panel.
 */
function dibujarRazones(datos, estado, { aLlamar }) {
  const razones = razonesFrecuentes(datos, estado);
  const grupo = (titulo, esAtendible, maximo) => {
    const filas = razones
      .filter((razon) => razon.Atendible === esAtendible)
      .slice(0, maximo)
      .map((razon) => {
        const esElegida = razon.Variable === estado.razon;
        const contenido =
          `<span class="vigilar">${escapar(iniciarMayuscula(razonCorta(datos, razon.Variable)))}</span>` +
          `${barra(razon.Alumnos / aLlamar.length, esAtendible)}<span class="num">${razon.Alumnos}</span>`;
        return pulsador({ razon: esElegida ? "" : razon.Variable }, contenido, "razon", esElegida);
      });
    return filas.length ? `<h3>${titulo}</h3>${filas.join("")}` : "";
  };
  return caja(
    ZONAS.razones,
    `<h2>Por qué están en la lista</h2>` +
      grupo("Se puede conversar", true, RAZONES_POR_GRUPO.conversar) +
      grupo("Contexto, no se atiende", false, RAZONES_POR_GRUPO.contexto),
    `panel panel-razones${estado.razon ? " con-elegida" : ""}`,
  );
}

// Lista

/**
 * Las razones de un alumno, separadas en lo que se puede conversar y lo que solo da contexto (D36).
 * @param {object} fila - fila de la lista.
 * @returns {{conversar: string, contexto: string}} los dos textos, con mayúscula inicial.
 */
function separarRazones(fila) {
  const razones = [
    [fila.Razon1, fila.Atendible1],
    [fila.Razon2, fila.Atendible2],
    [fila.Razon3, fila.Atendible3],
  ].filter(([texto]) => texto);
  const unir = (esAtendible) =>
    iniciarMayuscula(
      razones
        .filter(([, atendible]) => atendible === esAtendible)
        .map(([texto]) => texto)
        .join("; "),
    );
  return { conversar: unir(true), contexto: unir(false) };
}

/**
 * Una fila de la lista.
 * @param {object} fila - fila de la lista.
 * @returns {string} el marcado de la fila.
 */
function dibujarAlumno(fila) {
  const { conversar, contexto } = separarRazones(fila);
  const carrera = fila.Turno === "nocturno" ? `${fila.Carrera} (nocturno)` : fila.Carrera;
  return (
    `<div class="alumno${fila.EnCapacidad ? " a-llamar" : ""}"><span class="num puesto">${fila.Puesto}</span>` +
    `<span>${fila.IdAlumno}</span><span>${escapar(carrera)}</span>` +
    `<span class="riesgo"><b>${textoProbabilidad(fila.Probabilidad)}</b>${barra(fila.Probabilidad, fila.EnCapacidad)}</span>` +
    `<span>${escapar(conversar)}</span>` +
    `<span class="suave">${escapar(contexto)}</span></div>`
  );
}

/**
 * Lo que dice la lista bajo su título: qué alumnos trae según lo elegido.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @param {object[]} filas - las filas de la lista, ya con la razón elegida.
 * @returns {string} la línea.
 */
function alcanceLista(datos, estado, { aLlamar, filas: alumnos, resumen, alcance }, filas) {
  if (estado.razon) {
    const conRazon = filas.filter((fila) => fila.EnCapacidad).length;
    return `Solo con esta razón: ${razonCorta(datos, estado.razon)}. ${conRazon} de los ${aLlamar.length} a llamar`;
  }
  if (alcance) {
    return `${aLlamar.length} a llamar de sus ${formatear(alumnos.length, 0)} alumnos`;
  }
  const ultimo = aLlamar.at(-1);
  return (
    `Los ${resumen.Capacidad} primeros de ${formatear(resumen.Alumnos, 0)}; el último es ${ultimo.IdAlumno}, ` +
    `de ${ultimo.Carrera}, con ${textoProbabilidad(ultimo.Probabilidad)}`
  );
}

/**
 * La lista de alumnos en orden de riesgo, con la línea donde terminan las llamadas de la semana.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el marcado del panel.
 */
function dibujarAlumnos(datos, estado, recorte) {
  const filas = recorte.filas.filter((fila) => !estado.razon || tieneRazon(fila, estado.razon));
  const ultimoALlamar = filas.findLastIndex((fila) => fila.EnCapacidad);
  const corte = `<p class="corte-lista">Hasta aquí, las llamadas de esta semana. Después, la semana siguiente</p>`;
  const cuerpo = filas.map((fila, indice) => dibujarAlumno(fila) + (indice === ultimoALlamar ? corte : "")).join("");
  return caja(
    ZONAS.lista,
    `<h2>A quién llamar, en orden de riesgo</h2>` +
      `<p class="sub" data-prosa>${escapar(alcanceLista(datos, estado, recorte, filas))}</p>` +
      `<p class="leyenda"><span class="llave foco">A llamar esta semana</span><span class="llave">La semana siguiente</span></p>` +
      `<div class="alumno encabezado"><span class="num">Puesto</span><span>Alumno</span><span>Carrera</span>` +
      `<span>Riesgo de abandono</span><span>Qué conversar en la llamada</span><span>Contexto, no se atiende</span></div>` +
      `<div class="cuerpo-lista">${cuerpo}</div>`,
    "panel panel-lista",
  );
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {{colores: Record<string, string>, fotos: Map<string, string>}} recursos - colores y fotos.
 * @returns {{titular: string, contenido: string}} el titular y el marcado de la página.
 */
export function dibujarLista(datos, estado, { colores, fotos }) {
  const recorte = recortar(datos, estado);
  return {
    titular: titular(datos, estado, recorte),
    contenido:
      dibujarFotos(datos, estado, fotos) +
      dibujarCifra(recorte) +
      dibujarCurva(datos, recorte, colores) +
      dibujarRazones(datos, estado, recorte) +
      dibujarAlumnos(datos, estado, recorte),
  };
}
