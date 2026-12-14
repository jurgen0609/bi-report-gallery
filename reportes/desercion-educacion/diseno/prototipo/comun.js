// Propósito : reúne lo que comparten las páginas del prototipo: estado del chip Carrera en la URL, lectura de
//             datos.json por carrera o turno, formato de cifras y de probabilidades, y piezas de marcado.
// Entradas  : la URL de la página, las filas de datos.json y los colores del modo oscuro de los tokens del nivel
//             operativo.
// Salidas   : funciones puras que devuelven valores, textos o marcado.

// Las cifras usan coma de miles y punto decimal, como la spec; el signo menos es U+2212.
const FORMATO = "en-US";
const MENOS = "−";
export const TURNOS = ["diurno", "nocturno"];
// Una probabilidad que redondea a 0.0 % o a 100.0 % se dice como cota: la del modelo nunca es 0 ni 1.
const PROBABILIDAD_MAXIMA = 0.9995;
const PROBABILIDAD_MINIMA = 0.0005;
const FILTROS = ["carrera", "turno", "panel", "ayuda"];
// Frase de cada variable para el titular: dice el sentido en que la razón sube el riesgo, que la etiqueta de la
// variable no dice porque también nombra el peso de la página 2.
const FRASES_TITULAR = {
  unidades_aprobadas_s1: "pocas unidades aprobadas en el 1er semestre",
  pension_al_dia: "pensión no al día",
  deudor: "deuda con la institución",
  unidades_sin_evaluacion_s1: "unidades sin evaluación en el 1er semestre",
  nota_s1: "nota media baja en el 1er semestre",
};

/**
 * Lee los colores del modo oscuro de un archivo de tokens DTCG.
 * @param {object} tokens - tokens.json del nivel.
 * @returns {Record<string, string>} el color de cada rol.
 */
export function leerColores(tokens) {
  return Object.fromEntries(Object.entries(tokens.color.oscuro).map(([rol, token]) => [rol, token.$value]));
}

// Estado en la URL

/**
 * Lee el estado del chip de la URL y lo corrige contra los datos: una carrera que no existe se quita, y una
 * carrera elegida manda sobre el turno, porque cada carrera tiene un solo turno.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - datos.json.
 * @returns {{carrera: string, turno: string, panel: string, ayuda: string}} el estado, con cadena vacía en lo que
 *   no se eligió.
 */
export function leerEstado(parametros, datos) {
  const estado = Object.fromEntries(FILTROS.map((filtro) => [filtro, parametros.get(filtro) ?? ""]));
  const carrera = datos.consultas.carreras.find((fila) => String(fila.CodigoCarrera) === estado.carrera);
  estado.carrera = carrera ? estado.carrera : "";
  estado.turno = !carrera && TURNOS.includes(estado.turno) ? estado.turno : "";
  estado.panel = estado.panel === "carrera" ? "carrera" : "";
  return estado;
}

/**
 * Arma el enlace a otro estado: el actual con los cambios pedidos, sin los filtros vacíos.
 * @param {object} estado - el estado actual.
 * @param {object} cambios - filtros que cambian; cadena vacía para quitarlos.
 * @param {string} pagina - p1 o p2.
 * @returns {string} el href relativo.
 */
export function enlace(estado, cambios, pagina) {
  const nuevo = { ...estado, panel: "", ayuda: "", ...cambios };
  const parametros = new URLSearchParams();
  for (const filtro of FILTROS) {
    if (nuevo[filtro]) {
      parametros.set(filtro, nuevo[filtro]);
    }
  }
  const consulta = parametros.toString();
  return `${consulta ? `?${consulta}` : "?"}#${pagina}`;
}

// Lectura de datos.json

/**
 * Si una carrera entra en el filtro elegido.
 * @param {{CodigoCarrera: number, Turno: string}} fila - fila con carrera y turno.
 * @param {object} estado - estado de la URL.
 * @returns {boolean} si la fila queda.
 */
export function entraEnFiltro(fila, estado) {
  if (estado.carrera) {
    return String(fila.CodigoCarrera) === estado.carrera;
  }
  return estado.turno ? fila.Turno === estado.turno : true;
}

/**
 * La carrera elegida, o null.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {object|null} la fila de carreras.
 */
export function carreraElegida(datos, estado) {
  return datos.consultas.carreras.find((fila) => String(fila.CodigoCarrera) === estado.carrera) ?? null;
}

/**
 * Nombre de una carrera con su turno solo si es nocturno: Gestión y Servicio Social tienen los dos.
 * @param {{Carrera: string, Turno: string}} carrera - fila de carreras o de la lista.
 * @returns {string} el nombre.
 */
export function nombreCarrera(carrera) {
  return carrera.Turno === "nocturno" ? `${carrera.Carrera} (nocturno)` : carrera.Carrera;
}

/**
 * Lo que dice el chip y el titular del filtro elegido.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {string} el nombre del filtro, o cadena vacía sin filtro.
 */
export function nombreFiltro(datos, estado) {
  const carrera = carreraElegida(datos, estado);
  if (carrera) {
    return nombreCarrera(carrera);
  }
  return estado.turno ? `Turno ${estado.turno}` : "";
}

/**
 * El valor de una métrica de hecho_metrica.
 * @param {object} datos - datos.json.
 * @param {string} modelo - logística, regla, azar, boosting o sensibilidad.
 * @param {string} metrica - K1, K2, K3 o K5.
 * @param {string} muestra - prueba o media de validación.
 * @returns {number} el valor.
 * @throws {Error} si la métrica no está.
 */
export function metrica(datos, modelo, metrica, muestra) {
  const fila = datos.consultas.metricas.find(
    (candidata) => candidata.Modelo === modelo && candidata.Metrica === metrica && candidata.Muestra === muestra,
  );
  if (!fila) {
    throw new Error(`Falta la métrica ${metrica} de ${modelo} en ${muestra}`);
  }
  return fila.Valor;
}

/**
 * La fila de una variable del catálogo.
 * @param {object} datos - datos.json.
 * @param {string} variable - nombre técnico.
 * @returns {object} la fila de variables.
 * @throws {Error} si la variable no está en el catálogo.
 */
export function leerVariable(datos, variable) {
  const fila = datos.consultas.variables.find((candidata) => candidata.Variable === variable);
  if (!fila) {
    throw new Error(`La variable ${variable} no está en el catálogo`);
  }
  return fila;
}

/**
 * La frase de una variable para el titular.
 * @param {object} datos - datos.json.
 * @param {string} variable - nombre técnico.
 * @returns {string} la frase en minúscula.
 */
export function fraseTitular(datos, variable) {
  const etiqueta = leerVariable(datos, variable).Etiqueta;
  return FRASES_TITULAR[variable] ?? etiqueta.charAt(0).toLowerCase() + etiqueta.slice(1);
}

/**
 * El nombre de una razón frecuente: la frase del titular con mayúscula inicial, que dice el sentido del riesgo.
 * @param {object} datos - datos.json.
 * @param {string} variable - nombre técnico.
 * @returns {string} el nombre, «Pensión no al día».
 */
export function nombreRazon(datos, variable) {
  const frase = fraseTitular(datos, variable);
  return frase.charAt(0).toUpperCase() + frase.slice(1);
}

/**
 * Las razones de los alumnos a llamar del filtro, sumadas por variable y ordenadas de la más frecuente a la menos,
 * con el nombre técnico como desempate.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @returns {{Variable: string, Atendible: boolean, Alumnos: number}[]} una fila por variable.
 */
export function razonesFrecuentes(datos, estado) {
  const turnoPorCarrera = new Map(datos.consultas.carreras.map((fila) => [fila.CodigoCarrera, fila.Turno]));
  const suma = new Map();
  for (const fila of datos.consultas.razones) {
    if (!entraEnFiltro({ ...fila, Turno: turnoPorCarrera.get(fila.CodigoCarrera) }, estado)) {
      continue;
    }
    const previa = suma.get(fila.Variable) ?? { Variable: fila.Variable, Atendible: fila.Atendible, Alumnos: 0 };
    suma.set(fila.Variable, { ...previa, Alumnos: previa.Alumnos + fila.Alumnos });
  }
  return [...suma.values()].sort((a, b) => b.Alumnos - a.Alumnos || a.Variable.localeCompare(b.Variable));
}

// Formato

/**
 * Formatea un número sin signo forzado.
 * @param {number} valor - la cifra.
 * @param {number} decimales - decimales a mostrar.
 * @returns {string} la cifra con coma de miles, punto decimal y menos tipográfico.
 */
export function formatear(valor, decimales) {
  const texto = Math.abs(valor).toLocaleString(FORMATO, {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  });
  return valor < 0 && Number(texto.replace(/,/g, "")) !== 0 ? MENOS + texto : texto;
}

/**
 * Una fracción como porcentaje.
 * @param {number} fraccion - valor de 0 a 1.
 * @param {number} [decimales] - decimales a mostrar; 1 por defecto.
 * @returns {string} el texto, 44.4 %.
 */
export function porcentaje(fraccion, decimales = 1) {
  return `${formatear(100 * fraccion, decimales)} %`;
}

/**
 * Una probabilidad del modelo con un decimal, o su cota si redondea a 0.0 % o a 100.0 %.
 * @param {number} probabilidad - valor de 0 a 1, con 4 decimales.
 * @returns {string} el texto, 97.3 % o más de 99.9 %.
 */
export function textoProbabilidad(probabilidad) {
  if (probabilidad >= PROBABILIDAD_MAXIMA) {
    return "más de 99.9 %";
  }
  return probabilidad < PROBABILIDAD_MINIMA ? "menos de 0.1 %" : porcentaje(probabilidad);
}

/**
 * Una diferencia de fracciones en puntos porcentuales.
 * @param {number} diferencia - la resta de dos fracciones.
 * @param {number} [decimales] - decimales a mostrar; 2 por defecto, como K7.
 * @returns {string} el texto, 6.16 pp.
 */
export function puntos(diferencia, decimales = 2) {
  return `${formatear(100 * diferencia, decimales)} pp`;
}

/**
 * Escapa un texto para insertarlo en HTML.
 * @param {string} texto - el texto.
 * @returns {string} el texto escapado.
 */
export function escapar(texto) {
  return String(texto).replace(/[&<>"]/g, (caracter) => `&#${caracter.charCodeAt(0)};`);
}

// Piezas de marcado

/**
 * Bloque absoluto en el lienzo de 1920x1080.
 * @param {{x: number, y: number, w: number, h: number}} zona - posición y tamaño.
 * @param {string} contenido - marcado interior.
 * @param {string} [clase] - clases CSS.
 * @param {string} [estilo] - declaraciones CSS que se suman a la posición.
 * @returns {string} el div posicionado.
 */
export function caja(zona, contenido, clase = "", estilo = "") {
  return (
    `<div class="abs ${clase}" style="left:${zona.x}px;top:${zona.y}px;width:${zona.w}px;height:${zona.h}px;${estilo}">` +
    `${contenido}</div>`
  );
}

/**
 * La etiqueta que marca una razón de contexto: el tutor no la puede atender (D36).
 * @returns {string} el marcado de la etiqueta.
 */
export function etiquetaContexto() {
  return '<span class="contexto">contexto</span>';
}
