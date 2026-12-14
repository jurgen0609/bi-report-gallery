// Propósito : dibuja los dos overlays del reporte: «¿Cómo leer?» (corte, capacidad, probabilidad, razones, cohorte
//             de prueba, por qué no se muestra quién abandonó y notación) y «Origen y cifras de control» (cita de UCI
//             y licencia, institución renombrada, model card y C1 a C16 con su estado).
// Entradas  : datos.json (cuadre y origen) y los colores de los tokens.
// Salidas   : el marcado de cada overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, formatear } from "./comun.js";

const ZONA_LEER = { x: 1240, y: 84, w: 680, h: 996 };
const ZONA_ORIGEN = { x: 110, y: 140, w: 1700, h: 680 };
const URL_MODEL_CARD = "https://github.com/jurgen0609/bi-report-gallery/blob/main/ml/desercion/model_card.md";
const URL_UCI = "https://doi.org/10.24432/C5MC89";
const SECCIONES_LEER = [
  {
    titulo: "El corte: cierre del 1er semestre",
    texto:
      "La lista usa lo que se sabe al cerrar el primer semestre: cómo ingresó cada alumno y cómo le fue en ese " +
      "semestre. Nada del segundo, que todavía no pasó.",
  },
  {
    titulo: "La capacidad: 133 llamadas",
    texto:
      "Es el 15 % de los 885 alumnos, redondeado hacia arriba: lo que un tutor alcanza a llamar. Es de toda la " +
      "cohorte. Elegir una carrera filtra la lista, no reparte las 133 entre carreras.",
  },
  {
    titulo: "Cómo leer una probabilidad",
    texto:
      "97.3 % quiere decir que, de cada 100 alumnos con ese puntaje, unos 97 abandonan. La página 2 muestra cuánto " +
      "se cumple, decil por decil. Va con un decimal; más de 99.9 % es la que redondea a 100.",
  },
  {
    titulo: "De dónde salen las razones",
    texto:
      "Son las 3 variables que más suben el puntaje de ese alumno, de mayor a menor. Las atendibles (notas, avance, " +
      "pensión, deuda, beca) dicen qué ofrecer en la llamada. Las de contexto, en gris, explican el puntaje pero el " +
      "tutor no las puede cambiar: la carrera, la edad o la familia.",
  },
  {
    titulo: "Por qué la lista es la cohorte de prueba",
    texto:
      "El modelo se entrenó con 3,539 alumnos y se evalúa con los otros 885, que nunca vio. La lista es la de esos " +
      "885: así sus cifras se pueden comprobar.",
  },
  {
    titulo: "Por qué no dice quién abandonó",
    texto:
      "Al cierre del primer semestre el tutor no lo sabe. Mostrarlo volvería la lista una respuesta y no una " +
      "decisión. La página 2 usa el resultado real solo en agregados, para medir al modelo.",
  },
  {
    titulo: "Notación",
    texto:
      "Azul: a llamar esta semana. Gris: el resto, y las razones de contexto. Sin rojo ni verde: la lista dice " +
      "«a llamar», no «malo». En la página 2, el modelo va en línea sólida, la regla en discontinua y el azar en " +
      "punteada, para leerse también sin color.",
  },
];
const CIFRAS_CONTROL = [
  {
    codigo: "c01",
    nombre: "C1 Archivo",
    tipo: "exacta",
    valor: () => "ZIP y data.csv con su sha256",
    fuera: "Prueba del CI",
  },
  {
    codigo: "c02",
    nombre: "C2 Forma",
    tipo: "exacta",
    valor: (v) => `${v("c02_filas")} filas, ${v("c02_columnas")} columnas`,
  },
  {
    codigo: "c03",
    nombre: "C3 Clases",
    tipo: "exacta",
    valor: (v) => `Abandona ${v("c03_abandona")}, no abandona ${v("c03_no_abandona")}`,
  },
  { codigo: "c04", nombre: "C4 Carreras", tipo: "exacta", valor: (v) => `${v("c04_carreras")} carreras` },
  {
    codigo: "c05",
    nombre: "C5 Partición",
    tipo: "exacta",
    valor: (v) =>
      `Prueba ${v("c05_prueba")} (${v("c05_prueba_abandonos")} abandonos), entrenamiento ${v("c05_entrenamiento")}`,
  },
  { codigo: "c06", nombre: "C6 Capacidad", tipo: "exacta", valor: (v) => v("c06_capacidad") },
  {
    codigo: "c07",
    nombre: "C7 Lista blanca",
    tipo: "exacta",
    valor: (v) => `${v("c07_variables")} variables; ${v("c07_variables_sensibilidad")} sin las 3 ambiguas`,
  },
  {
    codigo: "c08",
    nombre: "C8 Regla simple",
    tipo: "exacta",
    valor: (v) => `Marca a ${v("c08_marcados")} de ${v("c02_filas")}`,
  },
  { codigo: "c09", nombre: "C9 Grupos", tipo: "exacta", valor: (v, contar) => `${contar("c09_")} conteos de grupo` },
  {
    codigo: "c10",
    nombre: "C10 Prueba de fuga",
    tipo: "igualdad",
    valor: () => "Solo las 26 de la lista blanca",
    fuera: "Prueba de ML",
  },
  {
    codigo: "c11",
    nombre: "C11 Partición estable",
    tipo: "igualdad",
    valor: () => "Huella de los 885 ids",
    fuera: "Prueba de ML",
  },
  {
    codigo: "c12",
    nombre: "C12 Sumas del gold",
    tipo: "igualdad",
    valor: () => "Deciles, grupos y capacidad",
    fuera: "Gate de datos",
  },
  {
    codigo: "c13",
    nombre: "C13 Abandono esperado",
    tipo: "igualdad",
    valor: (v) => `K4 = ${v("c13_abandono_esperado")}`,
  },
  {
    codigo: "c14",
    nombre: "C14 Huella de predicciones",
    tipo: "igualdad",
    valor: () => "La misma en Linux y Windows",
    fuera: "Gate de datos",
  },
  {
    codigo: "c15",
    nombre: "C15 Métricas del modelo",
    tipo: "medida en M1",
    valor: (v, contar) => `${contar("c15_")} métricas a 4 decimales`,
  },
  {
    codigo: "c16",
    nombre: "C16 Azar",
    tipo: "exacta",
    valor: (v, contar, crudo) => `Recall en la capacidad ${formatear(100 * Number(crudo("c16_recall_azar")), 2)} %`,
  },
];

/**
 * Dibuja el overlay «¿Cómo leer?» como un panel lateral.
 * @returns {string} el marcado del overlay.
 */
export function dibujarComoLeer() {
  const secciones = SECCIONES_LEER.map(
    (seccion) => `<h3>${escapar(seccion.titulo)}</h3><p>${escapar(seccion.texto)}</p>`,
  ).join("");
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Cómo leer este reporte</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>${secciones}`;
  return caja(ZONA_LEER, contenido, "overlay lateral");
}

/**
 * Formatea una cifra del manifiesto con los decimales que fija el propio manifiesto.
 * @param {string} texto - el valor del manifiesto.
 * @returns {string} la cifra con coma de miles y punto decimal.
 */
function cifraManifiesto(texto) {
  const decimales = texto.includes(".") ? texto.split(".")[1].length : 0;
  return formatear(Number(texto), decimales);
}

/**
 * Una fila de la tabla de cifras de control: su valor, cuántas cifras tiene en Python y cuántas cuadra el reporte.
 * @param {object} cifra - definición de la cifra.
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} la fila.
 */
function filaControl(cifra, datos, colores) {
  const totales = datos.origen.totales;
  const v = (codigo) => cifraManifiesto(totales[codigo]);
  const contar = (prefijo) => Object.keys(totales).filter((codigo) => codigo.startsWith(prefijo)).length;
  const enPython = contar(`${cifra.codigo}_`);
  // Una cifra que el reporte lee en la página y en el overlay cuenta una vez.
  const delCodigo = datos.cuadre.filter((entrada) => entrada.cifra.startsWith(`${cifra.codigo}_`));
  const enReporte = [...new Set(delCodigo.map((entrada) => entrada.cifra))];
  const cuadradas = enReporte.filter((codigo) =>
    delCodigo.filter((entrada) => entrada.cifra === codigo).every((entrada) => entrada.cuadra),
  ).length;
  let reporte = `<span class="suave">${cifra.fuera ?? "no se muestra"}</span>`;
  let estado = `<span class="suave">${cifra.fuera ? "en el CI" : ""}</span>`;
  if (enReporte.length) {
    const cuadra = cuadradas === enReporte.length;
    reporte = `${cuadradas} de ${enReporte.length}`;
    estado = `<span class="fuerte" style="color:${cuadra ? colores.tinta : colores.falla}">${cuadra ? "Cuadra" : "No cuadra"}</span>`;
  }
  return (
    `<tr><td>${escapar(cifra.nombre)}</td><td class="suave">${cifra.tipo}</td><td>${cifra.valor(v, contar, (codigo) => totales[codigo])}</td>` +
    `<td class="num">${enPython || "sin cifra"}</td><td class="num">${reporte}</td><td class="num suave">en R4</td><td>${estado}</td></tr>`
  );
}

/**
 * Dibuja el overlay «Origen y cifras de control».
 * @param {object} datos - datos.json.
 * @param {Record<string, string>} colores - colores de los tokens.
 * @returns {string} el marcado del overlay.
 */
export function dibujarOrigen(datos, colores) {
  const filas = CIFRAS_CONTROL.map((cifra) => filaControl(cifra, datos, colores)).join("");
  const cuadradas = datos.cuadre.filter((entrada) => entrada.cuadra).length;
  const contenido =
    `<div class="cabeza-overlay"><p class="titulo-overlay">Origen y cifras de control</p>` +
    `<a class="cerrar" href="#" data-cerrar>Cerrar</a></div>` +
    `<div class="origen"><div class="origen-texto">` +
    `<h3>Datos reales, institución renombrada</h3><p>Alumnos reales y anónimos de un politécnico de Portugal que ` +
    `ingresaron entre 2008/09 y 2018/19. El Instituto Politécnico Brezania es un nombre ficticio: no existe. Cada ` +
    `alumno lleva un id sintético, sin nombre.</p>` +
    `<h3>Cita y licencia</h3><p>Realinho, V., Vieira Martins, M., Machado, J., &amp; Baptista, L. (2021). Predict ` +
    `Students' Dropout and Academic Success [Dataset]. UCI Machine Learning Repository. ` +
    `<a class="enlace" href="${URL_UCI}">${URL_UCI}</a>. Licencia CC BY 4.0.</p>` +
    `<h3>El modelo</h3><p>Regresión logística con 26 variables conocidas al corte, elegida contra un boosting y medida ` +
    `contra una regla simple y el azar. Supuestos, límites y desempeño por grupo, en la ` +
    `<a class="enlace" href="${URL_MODEL_CARD}">model card</a>. Semilla ${datos.origen.semilla}.</p></div>` +
    `<div class="origen-tabla"><h3>Cifras de control: Python, SQL y DAX tienen que coincidir sin tolerancia</h3>` +
    `<p class="suave">Este reporte lee ${datos.cuadre.length} cifras de su SQL y cuadra ${cuadradas} con los manifiestos de Python.</p>` +
    `<table><thead><tr><th>Cifra</th><th>Tipo</th><th>Valor</th><th class="num">Python</th><th class="num">Este reporte</th>` +
    `<th class="num">DAX</th><th>Estado</th></tr></thead><tbody>${filas}</tbody></table></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal");
}
