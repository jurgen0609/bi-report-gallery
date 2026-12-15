// Propósito : dibuja los dos overlays del reporte: «¿Cómo leer?», con marcadores numerados sobre la página y la misma
//             numeración en un panel lateral, y «Origen y cifras de control», con la cita y la licencia de los datos,
//             las medidas técnicas del modelo, los créditos de las fotos y C1 a C16 con su estado.
// Entradas  : datos.json, las fotos del manifiesto y los colores de los tokens.
// Salidas   : el marcado de cada overlay, en coordenadas del lienzo de 1920x1080.

import { caja, escapar, formatear, metrica, porcentaje, porcentajeDato, pulsador } from "./comun.js";

const ZONA_AYUDA = { x: 1480, y: 0, w: 440, h: 1080 };
const ZONA_ORIGEN = { x: 136, y: 96, w: 1736, h: 720 };
const LADO_MARCADOR = 28;
const URL_MODELO = "https://github.com/jurgen0609/bi-report-gallery/blob/main/ml/desercion/model_card.md";
const URL_DATOS = "https://doi.org/10.24432/C5MC89";
// Cada entrada lleva el punto donde se dibuja su marcador, en el margen izquierdo de lo que explica.
export const AYUDA = {
  p1: {
    entradas: [
      {
        x: 112,
        y: 178,
        titulo: "Un punto por alumno",
        texto:
          "Están los 885, del mayor riesgo a la izquierda al menor a la derecha. Los encendidos son el 15 % de mayor " +
          "riesgo: las 133 llamadas que alcanzan en la semana. Al filtrar, los demás se apagan sin moverse.",
      },
      {
        x: 112,
        y: 420,
        titulo: "Carreras",
        texto:
          "Cuántos de sus alumnos hay que llamar. Un clic en la foto filtra la página; otro clic, o la foto de todas, " +
          "la limpia. Filtrar no reparte las llamadas de nuevo: muestra cuántas de las 133 le tocan.",
      },
      {
        x: 512,
        y: 420,
        titulo: "De qué trata la llamada",
        texto:
          "Cada alumno está en un solo tema, según lo que más sube su riesgo. Un clic en un tema deja encendidos sus " +
          "puntos y solo sus alumnos en la lista. Para verlo dentro de una carrera, elígela en el filtro Carrera: un " +
          "clic en una foto suelta el tema. Con Ctrl, el clic en un tema conserva la foto.",
      },
      {
        x: 872,
        y: 420,
        titulo: "La lista",
        texto:
          "Un riesgo de 97 % quiere decir que, de cada 100 alumnos así, unos 97 abandonan. Primero va lo que se puede " +
          "conversar; al final, lo que explica el riesgo y no se puede cambiar en una llamada.",
      },
    ],
    cierre: {
      titulo: "Por qué no dice quién abandonó",
      texto:
        "La lista se arma al cierre del primer semestre, cuando todavía no se sabe. El resultado real solo se usa en " +
        "la página 2, para medir al modelo.",
    },
  },
  p2: {
    entradas: [
      {
        x: 112,
        y: 190,
        titulo: "Los 284 que abandonaron",
        texto:
          "Hay un punto por cada abandono. Los encendidos son cuántos encuentra cada método con 133 llamadas. La regla " +
          "simple marca a quien aprobó menos de la mitad de sus unidades o no tiene la pensión al día.",
      },
      {
        x: 1056,
        y: 190,
        titulo: "Si se llama a más alumnos",
        texto:
          "Hacia la derecha se llama a más; hacia arriba se encuentran más abandonos. Cuanto antes sube la línea, " +
          "mejor ordena el método. La raya vertical son las 133 llamadas de la semana.",
      },
      {
        x: 112,
        y: 560,
        titulo: "Si se cumple lo que dice",
        texto:
          "Los alumnos se juntan en 10 grupos por riesgo. Un punto sobre la línea: abandonó la parte que el modelo " +
          "dijo. Con unos 89 alumnos por grupo, un desvío de 10 puntos puede ser azar.",
      },
      {
        x: 640,
        y: 560,
        titulo: "Grupos de alumnos",
        texto:
          "De los abandonos de cada grupo, cuántos están entre los 133. Baja en los grupos que abandonan poco, como " +
          "los becarios, porque las llamadas van primero a los de mayor riesgo.",
      },
      {
        x: 1264,
        y: 560,
        titulo: "Qué pesa más",
        texto:
          "Cuánto mueve cada dato el puntaje. De la pensión, la deuda y la beca no se sabe cuándo se midieron; por " +
          "eso se probó el modelo sin ellas: encuentra 120 abandonos en vez de 126.",
      },
    ],
    cierre: {
      titulo: "Con qué alumnos se midió",
      texto:
        "El modelo aprendió con 3,539 alumnos y se mide con otros 885 que nunca vio. Esta página los usa a todos: no " +
        "cambia con los filtros de la lista.",
    },
  },
};
const CIFRAS_CONTROL = [
  {
    codigo: "c01",
    nombre: "C1 Archivo",
    valor: () => "ZIP y data.csv con su sha256",
    fuera: "Prueba del CI",
  },
  {
    codigo: "c02",
    nombre: "C2 Forma",
    valor: (v) => `${v("c02_filas")} filas, ${v("c02_columnas")} columnas`,
  },
  {
    codigo: "c03",
    nombre: "C3 Clases",
    valor: (v) => `Abandona ${v("c03_abandona")}, no abandona ${v("c03_no_abandona")}`,
  },
  { codigo: "c04", nombre: "C4 Carreras", valor: (v) => `${v("c04_carreras")}, con 2 que se dictan en dos turnos` },
  {
    codigo: "c05",
    nombre: "C5 Partición",
    valor: (v) =>
      `Prueba ${v("c05_prueba")} (${v("c05_prueba_abandonos")} abandonos), entrenamiento ${v("c05_entrenamiento")}`,
  },
  { codigo: "c06", nombre: "C6 Capacidad", valor: (v) => v("c06_capacidad") },
  {
    codigo: "c07",
    nombre: "C7 Datos permitidos",
    valor: (v) => `${v("c07_variables")} variables; ${v("c07_variables_sensibilidad")} sin los 3 de fecha dudosa`,
  },
  {
    codigo: "c08",
    nombre: "C8 Regla simple",
    valor: (v) => `Marca a ${v("c08_marcados")} de ${v("c02_filas")}`,
  },
  { codigo: "c09", nombre: "C9 Grupos", valor: (v, contar) => `${contar("c09_")} conteos de grupo` },
  {
    codigo: "c10",
    nombre: "C10 Prueba de fuga",
    valor: () => "Solo las 26 permitidas",
    fuera: "Prueba de ML",
  },
  {
    codigo: "c11",
    nombre: "C11 Partición estable",
    valor: () => "Huella de los 885 ids",
    fuera: "Prueba de ML",
  },
  {
    codigo: "c12",
    nombre: "C12 Sumas de control",
    valor: () => "Grupos y capacidad",
    fuera: "Gate de datos",
  },
  {
    codigo: "c13",
    nombre: "C13 Abandono esperado",
    valor: (v) => v("c13_abandono_esperado"),
  },
  {
    codigo: "c14",
    nombre: "C14 Predicciones",
    valor: () => "La misma en Linux y Windows",
    fuera: "Gate de datos",
  },
  {
    codigo: "c15",
    nombre: "C15 Métricas del modelo",
    valor: (v, contar) => `${contar("c15_")} métricas a 4 decimales`,
  },
  {
    codigo: "c16",
    nombre: "C16 Azar",
    valor: (v, contar, crudo) =>
      `Encontrados con 133 llamadas: ${formatear(100 * Number(crudo("c16_recall_azar")), 2)} %`,
  },
];

/**
 * Dibuja el overlay «¿Cómo leer?» de una página: marcadores sobre sus paneles y el panel lateral que los explica.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el marcado del overlay.
 */
export function dibujarAyuda(pagina) {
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
    `<div class="cabeza-overlay"><h2>¿Cómo leer esta página?</h2>${pulsador({}, "Cerrar", "cerrar")}</div>` +
    `<p class="suave">Los números coinciden con los de la página.</p>${explicaciones.join("")}` +
    `<div class="entrada cierre"><div><h3>${escapar(cierre.titulo)}</h3><p>${escapar(cierre.texto)}</p></div></div>`;
  return marcadores.join("") + caja(ZONA_AYUDA, panel, "overlay lateral");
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
  // Una cifra que el reporte lee en la página y en el overlay cuenta una vez.
  const delCodigo = datos.cuadre.filter((entrada) => entrada.cifra.startsWith(`${cifra.codigo}_`));
  const enReporte = [...new Set(delCodigo.map((entrada) => entrada.cifra))];
  const cuadradas = enReporte.filter((codigo) =>
    delCodigo.filter((entrada) => entrada.cifra === codigo).every((entrada) => entrada.cuadra),
  ).length;
  let estado = `<span class="suave">${cifra.fuera ?? "no se muestra"}</span>`;
  if (enReporte.length) {
    const cuadra = cuadradas === enReporte.length;
    estado = `<span style="color:${cuadra ? colores.bien : colores.falla}">${cuadra ? "Cuadra" : "No cuadra"}, ${cuadradas} de ${enReporte.length}</span>`;
  }
  return (
    `<tr><td>${escapar(cifra.nombre)}</td><td>${cifra.valor(v, contar, (codigo) => totales[codigo])}</td>` +
    `<td class="num">${contar(`${cifra.codigo}_`) || ""}</td><td>${estado}</td></tr>`
  );
}

/**
 * Las medidas técnicas del modelo, para quien las quiera comparar con la ficha del modelo.
 * @param {object} datos - datos.json.
 * @returns {string} las tablas.
 */
function dibujarMedidas(datos) {
  const prueba = (modelo, codigo) => metrica(datos, modelo, codigo, "prueba");
  const modelos = [
    ["Modelo", "logística"],
    ["Regla simple", "regla"],
    ["Al azar", "azar"],
  ].map(
    ([nombre, clave]) =>
      `<tr><td>${nombre}</td><td class="num">${porcentaje(prueba(clave, "K2"), 2)}</td>` +
      `<td class="num">${formatear(prueba(clave, "K1"), 4)}</td>` +
      `<td class="num">${clave === "regla" ? "no aplica" : formatear(prueba(clave, "K5"), 4)}</td></tr>`,
  );
  const grupos = datos.consultas.calibracion.map(
    (fila) =>
      `<tr><td class="num">${fila.Decil}</td><td class="num">${fila.Alumnos}</td>` +
      `<td class="num">${porcentajeDato(fila.ProbabilidadMedia)}</td><td class="num">${porcentajeDato(fila.TasaReal)}</td></tr>`,
  );
  return (
    `<h3>Medidas técnicas, en la prueba</h3><table><thead><tr><th></th><th class="num">Recall</th>` +
    `<th class="num">PR-AUC</th><th class="num">Brier</th></tr></thead><tbody>${modelos.join("")}</tbody></table>` +
    `<h3>Lo que dice contra lo que pasó</h3><table><thead><tr><th class="num">Grupo</th><th class="num">Alumnos</th>` +
    `<th class="num">Dice</th><th class="num">Abandonan</th></tr></thead><tbody>${grupos.join("")}</tbody></table>`
  );
}

/**
 * Dibuja el overlay «Origen y cifras de control».
 * @param {object} datos - datos.json.
 * @param {{colores: Record<string, string>, creditos: object[]}} recursos - colores y fotos del manifiesto.
 * @returns {string} el marcado del overlay.
 */
export function dibujarOrigen(datos, { colores, creditos }) {
  const filas = CIFRAS_CONTROL.map((cifra) => filaControl(cifra, datos, colores)).join("");
  const cuadradas = datos.cuadre.filter((entrada) => entrada.cuadra).length;
  const fotos = creditos.map(({ categoria, credito, licencia, origen }) => {
    const texto = `${escapar(credito)}, ${licencia.startsWith("cc0") ? "" : "CC "}${licencia.toUpperCase()}`;
    const enlace = origen.startsWith("https://") ? `<a href="${origen}">${texto}</a>` : texto;
    return `<li><b>${escapar(categoria)}</b> ${enlace}</li>`;
  });
  const contenido =
    `<div class="cabeza-overlay"><h2>Origen y cifras de control</h2>${pulsador({}, "Cerrar", "cerrar")}</div>` +
    `<div class="origen"><div><h3>Datos reales, institución con otro nombre</h3>` +
    `<p>Alumnos reales y anónimos de un politécnico de Portugal que ingresaron entre 2008/09 y 2018/19. El Instituto ` +
    `Politécnico Brezania no existe. Cada alumno lleva un código propio, sin nombre.</p>` +
    `<h3>Cita y licencia</h3><p>Realinho, V., Vieira Martins, M., Machado, J., &amp; Baptista, L. (2021). Predict ` +
    `Students' Dropout and Academic Success [Dataset]. UCI Machine Learning Repository. ` +
    `<a href="${URL_DATOS}">${URL_DATOS}</a>. Licencia CC BY 4.0.</p>` +
    `<h3>El modelo</h3><p>Regresión logística con 26 datos conocidos al cierre del primer semestre. Supuestos y límites, ` +
    `en la <a href="${URL_MODELO}">ficha del modelo</a>.</p>` +
    `<h3>Fotos</h3><ul>${fotos.join("")}</ul></div><div>${dibujarMedidas(datos)}</div>` +
    `<div><h3>Cifras de control: ${cuadradas} de ${datos.cuadre.length} cuadran con Python</h3>` +
    `<table><thead><tr><th>Cifra</th><th>Valor</th><th class="num">Python</th><th>Este reporte</th></tr></thead>` +
    `<tbody>${filas}</tbody></table></div></div>`;
  return caja(ZONA_ORIGEN, contenido, "overlay modal");
}
