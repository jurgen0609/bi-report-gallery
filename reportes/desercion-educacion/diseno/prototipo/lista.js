// Propósito : dibuja la página 1, «Lista de acción»: un punto por alumno en orden de riesgo, con los que hay que llamar
//             encendidos; las carreras con su foto y los temas de la llamada, que filtran; y la lista de a quién llamar.
//             No muestra quién abandonó (D12).
// Entradas  : datos.json, el estado (carrera, turno y tema elegidos), las fotos y los colores de los tokens.
// Salidas   : el titular, el contexto y el marcado de la página, en coordenadas del lienzo de 1920x1080.

import {
  caja,
  entero,
  escapar,
  formatear,
  iniciarMayuscula,
  porcentaje,
  pulsador,
  textoProbabilidad,
} from "./comun.js";
import {
  SIN_FILTROS,
  TEMAS,
  VIA_FOTO,
  VIA_RIEL,
  entraEnFiltro,
  razonesFrecuentes,
  recortar,
  sumarCarreras,
  temaDe,
} from "./estado.js";
import { campoPuntos } from "./graficos.js";

const ZONAS = {
  puntos: { x: 136, y: 124, w: 1736, h: 208 },
  carreras: { x: 136, y: 356, w: 344, h: 676 },
  temas: { x: 536, y: 356, w: 304, h: 676 },
  lista: { x: 896, y: 356, w: 976, h: 676 },
};
const CARRERAS_EN_LISTA = 4;
const FOTO_TODAS = "Todas";
const FOTO_OTRAS = "Otras carreras";
const LARGO_TITULAR = 90;
const CONTEXTO = "Corte al cierre del 1er semestre. Riesgo de abandono estimado por el modelo.";
// Lo que se dice en el titular de quienes tienen cada razón: de uno y de varios. Si con la frase no entra, va la
// forma breve.
const FRASES_RAZON = {
  unidades_aprobadas_s1: ["aprobó pocas unidades", "aprobaron pocas unidades", "con pocas unidades aprobadas"],
  unidades_inscritas_s1: ["inscribió muchas unidades", "inscribieron muchas unidades", "con muchas unidades inscritas"],
  unidades_acreditadas_s1: ["tiene unidades acreditadas", "tienen unidades acreditadas", "con unidades acreditadas"],
  evaluaciones_s1: ["rindió pocas evaluaciones", "rindieron pocas evaluaciones", "con pocas evaluaciones"],
  unidades_sin_evaluacion_s1: [
    "tiene unidades sin evaluación",
    "tienen unidades sin evaluación",
    "con unidades sin evaluación",
  ],
  nota_s1: ["tiene una nota media baja", "tienen una nota media baja", "con nota media baja"],
  pension_al_dia: ["no tiene la pensión al día", "no tienen la pensión al día", "sin la pensión al día"],
  deudor: ["tiene una deuda", "tienen una deuda", "con deuda"],
  becario: ["no tiene beca", "no tienen beca", "sin beca"],
  desplazado: ["vive lejos de su lugar de origen", "viven lejos de su lugar de origen", "lejos de su lugar de origen"],
  necesidades_especiales: [
    "tiene necesidades especiales",
    "tienen necesidades especiales",
    "con necesidades especiales",
  ],
};
// Con lo que empieza una razón que es una falta.
const NEGACION = "no ";
// 8 por columna: los 885 ocupan todo el ancho del contenido.
const CAMPO = { porColumna: 8, paso: 15.66, radio: 5.5 };
const CAMPO_TEMA = { paso: 12.6, radio: 4.4, porFila: 24 };
const Y_ROTULOS = 48;
const Y_CAMPO = 59;
const Y_MARCAS = 202;
// Riesgos que se rotulan bajo los puntos, además del primero y el último a llamar.
const MARCAS_RIESGO = [
  { riesgo: 0.5, texto: "50 % de riesgo" },
  { riesgo: 0.25, texto: "25 %" },
  { riesgo: 0.1, texto: "10 %" },
  { riesgo: 0.03, texto: "3 %" },
];
// Cuánto se ve un punto: el de fuera de lo elegido queda como fondo; el que espera, más claro a mayor riesgo.
const OPACIDAD = { fuera: 0.13, esperaMinima: 0.3, esperaRango: 0.6 };
// La lista es del cierre del 1er semestre y ya lo dice la fila de filtros.
const PATRON_SEMESTRE = / (?:del|en el) 1er semestre/g;
// Una nota o un indicador dentro de una razón, que se escribe con los decimales de toda cifra del reporte.
const PATRON_CIFRA = /\d+\.\d+/g;

/**
 * Las dos formas de sumar al titular la razón más común: la frase completa y la breve.
 * @param {number} cantidad - los alumnos por llamar.
 * @param {{Variable: string, Alumnos: number}} razon - la razón y cuántos la tienen.
 * @returns {string[]} los dos finales, del más largo al más corto.
 */
function cerrarConRazon(cantidad, { Variable, Alumnos }) {
  const [deUno, deVarios, breve] = FRASES_RAZON[Variable];
  if (cantidad === 1) {
    return [`, y ${deUno}`, `, ${breve}`];
  }
  if (Alumnos === cantidad) {
    // «Todos no tienen» se lee mal: lo que a todos les falta se dice con «ninguno».
    const deTodos = deUno.startsWith(NEGACION) ? `ninguno ${deUno.slice(NEGACION.length)}` : `todos ${deVarios}`;
    return [`, y ${deTodos}`, `, todos ${breve}`];
  }
  return [`, y ${Alumnos} de ellos ${Alumnos === 1 ? deUno : deVarios}`, `, ${Alumnos} ${breve}`];
}

/**
 * El titular: cuántos llamar y la razón más común que se puede conversar en la llamada.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el titular, de 90 caracteres o menos.
 */
function titular(datos, estado, { aLlamar, alcance }) {
  const cantidad = aLlamar.length;
  if (!cantidad) {
    return `Ningún alumno${alcance && ` ${alcance}`} por llamar esta semana`;
  }
  const alumnos = `${cantidad} ${cantidad === 1 ? "alumno" : "alumnos"}`;
  const sujeto = alcance ? `${alumnos} ${alcance} por llamar` : `${alumnos} por llamar esta semana`;
  const razon = razonesFrecuentes(datos, estado).find((fila) => fila.Atendible);
  const finales = razon ? cerrarConRazon(cantidad, razon) : [];
  return finales.map((final) => sujeto + final).find((texto) => texto.length <= LARGO_TITULAR) ?? sujeto;
}

// Un punto por alumno

/**
 * El rótulo de los encendidos y el de los que esperan, según lo elegido.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {{llamar: string, esperar: string}} los dos textos.
 */
function rotularCampo(estado, { filas, aLlamar }) {
  if (estado.tema) {
    const conTema = aLlamar.filter((fila) => temaDe(fila) === estado.tema).length;
    const { nombre } = TEMAS.find(({ clave }) => clave === estado.tema);
    return { llamar: `${conTema} de los ${aLlamar.length} por llamar`, esperar: `Tema «${nombre}»` };
  }
  return {
    llamar: `${aLlamar.length} por llamar esta semana`,
    esperar: `${entero(filas.length - aLlamar.length)} quedan para después`,
  };
}

/**
 * Los 885 alumnos, un punto por cada uno, de mayor a menor riesgo. Una línea separa a los que hay que llamar. Lo que
 * no entra en lo elegido se apaga sin moverse de su lugar.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarCampo(datos, estado, recorte, colores) {
  const alumnos = datos.consultas.lista;
  const { Capacidad, Alumnos } = recorte.resumen;
  const { marcado } = campoPuntos(alumnos, CAMPO, (fila) => {
    const entra = entraEnFiltro(fila, estado) && (!estado.tema || temaDe(fila) === estado.tema);
    const espera = OPACIDAD.esperaMinima + OPACIDAD.esperaRango * fila.Probabilidad;
    return {
      color: fila.EnCapacidad ? colores.principal : colores.tintaSuave,
      opacidad: entra ? (fila.EnCapacidad ? 1 : espera) : OPACIDAD.fuera,
      titulo: `Puesto ${fila.Puesto}, ${fila.IdAlumno}, ${escapar(fila.Carrera)}: ${textoProbabilidad(fila.Probabilidad)}`,
    };
  });
  const xPuesto = (indice) => Math.floor(indice / CAMPO.porColumna) * CAMPO.paso;
  const xCorte = Math.ceil(Capacidad / CAMPO.porColumna) * CAMPO.paso - (CAMPO.paso - 2 * CAMPO.radio) / 2;
  const marcas = MARCAS_RIESGO.map(({ riesgo, texto }) => {
    const x = xPuesto(alumnos.findIndex((fila) => fila.Probabilidad < riesgo));
    return `<text x="${x.toFixed(1)}" y="${Y_MARCAS}" class="eje">${texto}</text>`;
  });
  const ultimo = alumnos[Capacidad - 1];
  const { llamar, esperar } = rotularCampo(estado, recorte);
  return caja(
    ZONAS.puntos,
    `<div class="cabeza-lista"><h2>Alumnos por riesgo</h2>` +
      `<p class="sub">Cada punto es un alumno, de mayor a menor riesgo.</p></div>` +
      `<svg class="campo-alumnos" width="${ZONAS.puntos.w}" height="${ZONAS.puntos.h}" role="img" ` +
      `aria-label="${Alumnos} alumnos en orden de riesgo. Los ${Capacidad} primeros son los que hay que llamar">` +
      `<text x="0" y="${Y_ROTULOS}" class="rotulo-llamar">${llamar}</text>` +
      `<text x="${(xCorte + 14).toFixed(1)}" y="${Y_ROTULOS}" class="eje">${esperar}</text>` +
      `<g transform="translate(0 ${Y_CAMPO})">${marcado}</g>` +
      `<line x1="${xCorte.toFixed(1)}" x2="${xCorte.toFixed(1)}" y1="${Y_ROTULOS - 14}" y2="${Y_MARCAS}" stroke="${colores.tinta}" stroke-width="1.5"/>` +
      `<text x="0" y="${Y_MARCAS}" class="eje">${textoProbabilidad(alumnos[0].Probabilidad)}</text>` +
      `<text x="${(xCorte - 8).toFixed(1)}" y="${Y_MARCAS}" text-anchor="end" class="eje">${textoProbabilidad(ultimo.Probabilidad)}</text>` +
      `${marcas.join("")}</svg>`,
  );
}

// Carreras

/**
 * Las carreras que se muestran con foto: todas y las 4 con más alumnos a llamar. Con una elegida en el filtro, todas
 * y esa.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @returns {{Carrera: string, Alumnos: number, ALlamar: number}[]} las filas, con Carrera vacía en la de todas.
 */
export function carrerasConFoto(datos, estado) {
  const carreras = sumarCarreras(datos, estado.turno);
  const todas = carreras.reduce(
    (suma, fila) => ({ ...suma, Alumnos: suma.Alumnos + fila.Alumnos, ALlamar: suma.ALlamar + fila.ALlamar }),
    { Carrera: "", Alumnos: 0, ALlamar: 0 },
  );
  const visibles =
    estado.via === VIA_RIEL
      ? carreras.filter((fila) => fila.Carrera === estado.carrera)
      : carreras.slice(0, CARRERAS_EN_LISTA);
  return [todas, ...visibles];
}

/**
 * Lo que dicen las carreras que no tienen foto: cuántas son y cuántos alumnos a llamar suman.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {object[]} conFoto - las filas con foto.
 * @returns {string} la nota, o una cadena vacía si la lista ya está en una sola carrera.
 */
function notaOtras(datos, estado, conFoto) {
  if (estado.via === VIA_RIEL) {
    return "";
  }
  const otras = sumarCarreras(datos, estado.turno).slice(CARRERAS_EN_LISTA);
  const aLlamar = conFoto[0].ALlamar - conFoto.slice(1).reduce((suma, fila) => suma + fila.ALlamar, 0);
  return otras.length
    ? `<p class="nota" data-prosa>Las otras ${otras.length} suman ${aLlamar} y están en el filtro Carrera.</p>`
    : "";
}

/**
 * Las carreras en una lista vertical, cada una con su foto y cuántos llamar. Un clic filtra la página; en la elegida o
 * en la de todas, la limpia. Elegir una foto suelta el tema (D57), como en Power BI, que guarda la selección de un solo
 * visual a la vez.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {Map<string, string>} fotos - la imagen de cada categoría.
 * @returns {string} el marcado.
 */
function dibujarCarreras(datos, estado, fotos) {
  const carreras = carrerasConFoto(datos, estado);
  const filas = carreras.map((fila) => {
    const esElegida = fila.Carrera === estado.carrera;
    const foto = fotos.get(fila.Carrera || FOTO_TODAS) ?? fotos.get(FOTO_OTRAS);
    const contenido =
      `<img src="${foto}" alt=""><span><span class="nombre-carrera">${escapar(fila.Carrera || "Todas las carreras")}</span>` +
      `<span class="detalle">${porcentaje(fila.ALlamar / fila.Alumnos)} de ${entero(fila.Alumnos)} alumnos</span></span>` +
      `<b class="cantidad">${fila.ALlamar}</b>`;
    const cambio = fila.Carrera && !esElegida ? { carrera: fila.Carrera, via: VIA_FOTO, tema: "" } : SIN_FILTROS;
    return pulsador(cambio, contenido, "carrera", esElegida);
  });
  return caja(ZONAS.carreras, `<h2>Llamadas por carrera</h2>${filas.join("")}${notaOtras(datos, estado, carreras)}`);
}

// Temas

/**
 * Para qué sirve la lista: cuántos abandonos espera el modelo entre los que hay que llamar y cuántos más encuentra que
 * la regla simple. Con un solo alumno se dice su riesgo.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el marcado.
 */
function dibujarPara({ aLlamar, esperado, resumen }) {
  const diferencia = resumen.HalladosModelo - resumen.HalladosRegla;
  const espera =
    aLlamar.length === 1
      ? `Su riesgo de abandono es de <b>${textoProbabilidad(aLlamar[0].Probabilidad)}</b>.`
      : `De los <b>${aLlamar.length}</b>, el modelo espera que abandonen <b>${formatear(esperado)}</b>.`;
  return (
    (aLlamar.length ? `<p class="sirve" data-prosa>${espera}</p>` : "") +
    `<p class="sirve" data-prosa>Con ${resumen.Capacidad} llamadas, la lista encuentra ${resumen.HalladosModelo} abandonos, ` +
    `${diferencia} más que una regla simple.</p>`
  );
}

/**
 * De qué trata la llamada: los que hay que llamar, partidos en 3 grupos sin cruce. Un clic en un tema filtra los
 * puntos y la lista; otro clic lo limpia. Si la carrera se eligió con una foto, el tema la suelta (D57); la elegida
 * en el filtro Carrera se mantiene.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado.
 */
function dibujarTemas(estado, { aLlamar, esperado, resumen }, colores) {
  const sueltaFoto = estado.via === VIA_FOTO ? { carrera: "", via: "" } : {};
  const temas = TEMAS.map(({ clave, nombre, detalle }) => {
    const filas = aLlamar.filter((fila) => temaDe(fila) === clave);
    const esElegido = clave === estado.tema;
    const opacidad = estado.tema && !esElegido ? OPACIDAD.esperaMinima : 1;
    const puntos = filas.map((_, indice) => {
      const x = (indice % CAMPO_TEMA.porFila) * CAMPO_TEMA.paso + CAMPO_TEMA.radio;
      const y = Math.floor(indice / CAMPO_TEMA.porFila) * CAMPO_TEMA.paso + CAMPO_TEMA.radio;
      return `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${CAMPO_TEMA.radio}"/>`;
    });
    const alto = Math.max(1, Math.ceil(filas.length / CAMPO_TEMA.porFila)) * CAMPO_TEMA.paso;
    const contenido =
      `<span class="nombre-tema"><span>${nombre}</span><b class="cantidad">${filas.length}</b></span>` +
      `<span class="detalle">${detalle}</span><svg width="${ZONAS.temas.w}" height="${alto.toFixed(1)}" aria-hidden="true" ` +
      `fill="${colores.principal}" opacity="${opacidad}">${puntos.join("")}</svg>`;
    return pulsador({ ...sueltaFoto, tema: esElegido ? "" : clave }, contenido, "tema", esElegido);
  });
  return caja(
    ZONAS.temas,
    `<h2>Temas de la llamada</h2>${temas.join("")}<div class="cierre-temas">${dibujarPara({ aLlamar, esperado, resumen })}</div>`,
  );
}

// Lista

/**
 * Las razones de un alumno, separadas en lo que se puede conversar y lo que solo da contexto (D36).
 * @param {object} fila - fila de la lista.
 * @returns {{conversar: string, contexto: string}} los dos textos, cada razón con mayúscula inicial.
 */
function separarRazones(fila) {
  const razones = [
    [fila.Razon1, fila.Atendible1],
    [fila.Razon2, fila.Atendible2],
    [fila.Razon3, fila.Atendible3],
  ].filter(([texto]) => texto);
  const unir = (esAtendible) =>
    razones
      .filter(([, atendible]) => atendible === esAtendible)
      .map(([texto]) => texto.replace(PATRON_SEMESTRE, "").replace(PATRON_CIFRA, (cifra) => formatear(Number(cifra))))
      .map(iniciarMayuscula)
      .join(". ");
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
    `<b>${fila.IdAlumno}</b><span>${escapar(carrera)}</span>` +
    `<span class="num">${textoProbabilidad(fila.Probabilidad)}</span>` +
    `<span>${escapar(conversar)}</span><span class="suave">${escapar(contexto)}</span></div>`
  );
}

/**
 * Lo que dice la lista bajo su título: qué alumnos trae según lo elegido.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @param {object[]} filas - las filas de la lista, ya con el tema elegido.
 * @returns {string} la línea.
 */
function alcanceLista(estado, { aLlamar, filas: alumnos, resumen, alcance }, filas) {
  if (estado.tema) {
    const { nombre } = TEMAS.find(({ clave }) => clave === estado.tema);
    const conTema = filas.filter((fila) => fila.EnCapacidad).length;
    return `Tema «${nombre}»: ${conTema} de los ${aLlamar.length} por llamar`;
  }
  if (alcance) {
    return `${aLlamar.length} por llamar de sus ${entero(alumnos.length)} alumnos`;
  }
  return `Los ${resumen.Capacidad} primeros de ${entero(resumen.Alumnos)}, en orden de riesgo`;
}

/**
 * La lista de alumnos en orden de riesgo, con la línea donde terminan las llamadas de la semana.
 * @param {object} estado - el estado.
 * @param {object} recorte - el recorte de lo elegido.
 * @returns {string} el marcado.
 */
function dibujarAlumnos(estado, recorte) {
  const filas = recorte.filas.filter((fila) => !estado.tema || temaDe(fila) === estado.tema);
  const ultimoALlamar = filas.findLastIndex((fila) => fila.EnCapacidad);
  const corte = `<p class="corte-lista">Hasta aquí, las llamadas de esta semana</p>`;
  const cuerpo = filas.map((fila, indice) => dibujarAlumno(fila) + (indice === ultimoALlamar ? corte : "")).join("");
  return caja(
    ZONAS.lista,
    `<div class="cabeza-lista"><h2>Lista de llamadas</h2><p class="sub" data-prosa>${escapar(alcanceLista(estado, recorte, filas))}</p></div>` +
      `<div class="alumno encabezado"><span class="num">Puesto</span><span>Alumno</span><span>Carrera</span>` +
      `<span class="num">Riesgo</span><span>Qué conversar</span><span>Contexto, no se atiende</span></div>` +
      `<div class="cuerpo-lista">${cuerpo}</div>`,
  );
}

/**
 * Dibuja la página 1.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @param {{colores: Record<string, string>, fotos: Map<string, string>}} recursos - colores y fotos.
 * @returns {{titular: string, contexto: string, contenido: string}} el titular, el contexto y el marcado de la página.
 */
export function dibujarLista(datos, estado, { colores, fotos }) {
  const recorte = recortar(datos, estado);
  return {
    titular: titular(datos, estado, recorte),
    contexto: CONTEXTO,
    contenido:
      dibujarCampo(datos, estado, recorte, colores) +
      dibujarCarreras(datos, estado, fotos) +
      dibujarTemas(estado, recorte, colores) +
      dibujarAlumnos(estado, recorte),
  };
}
