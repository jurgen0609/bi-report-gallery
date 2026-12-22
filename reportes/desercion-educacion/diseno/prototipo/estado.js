// Propósito : guarda qué está elegido en el prototipo (carrera, turno, tema, menú y ayuda), cómo cambia con cada
//             clic y qué alumnos quedan con esa elección.
// Entradas  : los parámetros de la URL, los cambios que piden los clics y datos.json.
// Salidas   : funciones puras que devuelven el estado y el recorte de datos que usa cada página.

export const TURNOS = ["diurno", "nocturno"];
const AYUDAS = ["leer"];
const MENUS = ["carrera", "turno"];
// Por dónde se eligió la carrera: el filtro recorta también la lista de fotos; un clic en una foto, no. La carrera de
// una foto y el tema no se suman (D57): elegir uno suelta el otro. La del filtro convive con el tema.
export const VIA_FOTO = "foto";
export const VIA_RIEL = "riel";
// De qué trata la llamada, según las razones del alumno que se pueden conversar. Son grupos sin cruce: suman a todos
// los que hay que llamar. Desplazamiento y necesidades especiales no son ninguno de los dos temas.
const VARIABLES_ESTUDIOS = new Set([
  "unidades_aprobadas_s1",
  "unidades_inscritas_s1",
  "unidades_acreditadas_s1",
  "evaluaciones_s1",
  "unidades_sin_evaluacion_s1",
  "nota_s1",
]);
const VARIABLES_PAGOS = new Set(["pension_al_dia", "deudor", "becario"]);
export const TEMAS = [
  { clave: "ambos", nombre: "Estudios y pagos", detalle: "Unidades o evaluaciones, y pensión o deuda" },
  { clave: "estudios", nombre: "Solo estudios", detalle: "Unidades o evaluaciones del semestre" },
  { clave: "pagos", nombre: "Solo pagos", detalle: "Pensión, deuda o beca" },
];
export const SIN_FILTROS = { carrera: "", via: "", turno: "", tema: "", menu: "", ayuda: "" };

/**
 * Las carreras por nombre, con sus turnos sumados: Gestión y Servicio Social tienen un código por turno.
 * @param {object} datos - datos.json.
 * @param {string} turno - turno elegido, o cadena vacía para los dos.
 * @returns {{Carrera: string, Alumnos: number, ALlamar: number}[]} una fila por carrera, de más a menos a llamar,
 *   con el nombre como desempate.
 */
export function sumarCarreras(datos, turno) {
  const suma = new Map();
  for (const fila of datos.consultas.carreras) {
    if (turno && fila.Turno !== turno) {
      continue;
    }
    const previa = suma.get(fila.Carrera) ?? { Carrera: fila.Carrera, Alumnos: 0, ALlamar: 0 };
    suma.set(fila.Carrera, {
      ...previa,
      Alumnos: previa.Alumnos + fila.Alumnos,
      ALlamar: previa.ALlamar + fila.EnCapacidad,
    });
  }
  return [...suma.values()].sort((a, b) => b.ALlamar - a.ALlamar || a.Carrera.localeCompare(b.Carrera, "es"));
}

/**
 * Los turnos en los que se dicta una carrera.
 * @param {object} datos - datos.json.
 * @param {string} carrera - nombre de la carrera, o cadena vacía para todas.
 * @returns {string[]} los turnos, en su orden fijo.
 */
export function turnosDe(datos, carrera) {
  const filas = datos.consultas.carreras.filter((fila) => !carrera || fila.Carrera === carrera);
  return TURNOS.filter((turno) => filas.some((fila) => fila.Turno === turno));
}

/**
 * Corrige un estado contra los datos: lo que no existe se quita, y un turno sin esa carrera también.
 * @param {object} estado - el estado por corregir.
 * @param {object} datos - datos.json.
 * @returns {object} el estado válido.
 */
function corregir(estado, datos) {
  const carrera = datos.consultas.carreras.some((fila) => fila.Carrera === estado.carrera) ? estado.carrera : "";
  return {
    carrera,
    via: carrera ? estado.via || VIA_RIEL : "",
    turno: turnosDe(datos, carrera).includes(estado.turno) ? estado.turno : "",
    tema: TEMAS.some(({ clave }) => clave === estado.tema) ? estado.tema : "",
    menu: MENUS.includes(estado.menu) ? estado.menu : "",
    ayuda: AYUDAS.includes(estado.ayuda) ? estado.ayuda : "",
  };
}

/**
 * Lee el estado inicial de la URL, para abrir o capturar el prototipo con algo ya elegido.
 * @param {URLSearchParams} parametros - los parámetros de la página.
 * @param {object} datos - datos.json.
 * @returns {object} el estado válido.
 */
export function leerEstado(parametros, datos) {
  const pedido = Object.fromEntries(Object.keys(SIN_FILTROS).map((clave) => [clave, parametros.get(clave) ?? ""]));
  return corregir(pedido, datos);
}

/**
 * Aplica el cambio que pide un clic. Cualquier clic cierra el menú y la ayuda, salvo que los pida.
 * @param {object} estado - el estado actual.
 * @param {object} cambio - las claves que cambian.
 * @param {object} datos - datos.json.
 * @returns {object} el estado nuevo, válido.
 */
export function cambiarEstado(estado, cambio, datos) {
  return corregir({ ...estado, menu: "", ayuda: "", ...cambio }, datos);
}

/**
 * Si una fila con carrera y turno entra en lo elegido.
 * @param {{Carrera: string, Turno: string}} fila - la fila.
 * @param {object} estado - el estado.
 * @returns {boolean} si la fila queda.
 */
export function entraEnFiltro(fila, estado) {
  return (!estado.carrera || fila.Carrera === estado.carrera) && (!estado.turno || fila.Turno === estado.turno);
}

/**
 * El tema de la llamada de un alumno.
 * @param {object} fila - fila de la lista.
 * @returns {string} ambos, estudios o pagos; cadena vacía si ninguna de sus 3 razones es de esos temas.
 */
export function temaDe(fila) {
  const variables = [fila.Variable1, fila.Variable2, fila.Variable3];
  const esEstudios = variables.some((variable) => VARIABLES_ESTUDIOS.has(variable));
  const esPagos = variables.some((variable) => VARIABLES_PAGOS.has(variable));
  if (esEstudios && esPagos) {
    return "ambos";
  }
  if (esEstudios) {
    return "estudios";
  }
  return esPagos ? "pagos" : "";
}

/**
 * El complemento del titular según lo elegido. El turno solo se nombra si distingue algo: en una carrera de un solo
 * turno ya se lee en su filtro.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @returns {string} «de Gestión (nocturno)», «del turno diurno» o cadena vacía sin filtro.
 */
function nombrarAlcance(datos, { carrera, turno }) {
  if (!carrera) {
    return turno && `del turno ${turno}`;
  }
  return turno && turnosDe(datos, carrera).length > 1 ? `de ${carrera} (${turno})` : `de ${carrera}`;
}

/**
 * Lo que la página 1 necesita de lo elegido: sus alumnos, los que hay que llamar y los abandonos esperados entre
 * ellos. El tema no entra aquí: solo filtra los puntos y la lista.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @returns {{filas: object[], aLlamar: object[], esperado: number, resumen: object, alcance: string}} el recorte;
 *   alcance es el complemento del titular, «de Gestión (nocturno)», o cadena vacía sin filtro.
 */
export function recortar(datos, estado) {
  const resumen = datos.consultas.resumen[0];
  const filas = datos.consultas.lista.filter((fila) => entraEnFiltro(fila, estado));
  const aLlamar = filas.filter((fila) => fila.EnCapacidad);
  // Sin filtro, el total sale de la consulta; con filtro, de sumar las probabilidades a 4 decimales, en enteros.
  const esperado =
    aLlamar.length === resumen.Capacidad
      ? resumen.AbandonoEsperado
      : aLlamar.reduce((suma, fila) => suma + Math.round(fila.Probabilidad * 10000), 0) / 10000;
  return { filas, aLlamar, esperado, resumen, alcance: nombrarAlcance(datos, estado) };
}

/**
 * Las razones de los alumnos a llamar de lo elegido, sumadas por variable, de la más frecuente a la menos, con el
 * nombre técnico como desempate.
 * @param {object} datos - datos.json.
 * @param {object} estado - el estado.
 * @returns {{Variable: string, Atendible: boolean, Alumnos: number}[]} una fila por variable.
 */
export function razonesFrecuentes(datos, estado) {
  const codigos = new Map(datos.consultas.carreras.map((fila) => [fila.CodigoCarrera, fila]));
  const suma = new Map();
  for (const fila of datos.consultas.razones) {
    if (!entraEnFiltro(codigos.get(fila.CodigoCarrera), estado)) {
      continue;
    }
    const previa = suma.get(fila.Variable) ?? { Variable: fila.Variable, Atendible: fila.Atendible, Alumnos: 0 };
    suma.set(fila.Variable, { ...previa, Alumnos: previa.Alumnos + fila.Alumnos });
  }
  return [...suma.values()].sort((a, b) => b.Alumnos - a.Alumnos || a.Variable.localeCompare(b.Variable));
}
