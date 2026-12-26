// Propósito : escribe cada frase del prototipo con todas sus variantes: titulares, subtítulos y acciones. Cada una será
//             una medida de presentación en el modelo.
// Entradas  : los datos indexados y el estado de los filtros.
// Salidas   : funciones puras que devuelven textos, y las reglas del orden y del foco (spec, sección 5).

import {
  MINIMO,
  PERSONAL,
  SIN_CONCLUSION,
  conSigno,
  formatear,
  leerPar,
  mayuscula,
  nombrarServicio,
  nombrarVentana,
} from "./comun.js";

const MAXIMO_FOCO = 3;
const ID_NO_DECLARADO = 7;
const MOTIVOS_CON_ACCION = 5;
const ESTANDAR_DIAS = 45;
const MES_FINAL = 12;
const LAS_DOS = "Las dos";
// Los 5 motivos que dependen del hospital, en su orden, y las salidas del primer año.
const ACCIONES = [
  { causa: "Horario y turnos", accion: "Revisar el rol de turnos", responsable: "Enfermería" },
  { causa: "Otra oferta laboral", accion: "Comparar el sueldo con el mercado", responsable: "RRHH" },
  { causa: "Sueldo", accion: "Revisar la escala salarial", responsable: "RRHH" },
  { causa: "Contrato no renovado", accion: "Decidir antes las renovaciones", responsable: "RRHH y enfermería" },
  { causa: "Jefatura y equipo", accion: "Conversar con el equipo y su jefatura", responsable: "Enfermería" },
  { causa: "Primer año", accion: "Alargar la tutoría de cada ingreso", responsable: "Enfermería" },
];
const TRAMOS = ["con hasta 3 meses", "de 3 a 12 meses", "de 1 a 3 años", "con más de 3 años"];

// Reglas de orden y de foco

/**
 * La posición del mayor valor; en un empate, la primera.
 * @param {number[]} valores - los valores.
 * @returns {number} el índice.
 */
function ubicarMayor(valores) {
  return valores.indexOf(Math.max(...valores));
}

/**
 * Las posiciones que tienen el mayor valor: más de una si hay empate, y entonces ninguna frase nombra a una sola.
 * @param {number[]} valores - los valores.
 * @returns {number[]} los índices.
 */
function elegirMayores(valores) {
  const mayor = Math.max(...valores);
  return valores.flatMap((valor, indice) => (valor === mayor ? [indice] : []));
}

/**
 * Los motivos más declarados, que la página marca con el color fuerte; «No declarado» no cuenta.
 * @param {object} datos - de indexarDatos.
 * @param {object} celda - los indicadores.
 * @returns {number[]} las claves de los motivos.
 */
export function elegirMotivosMayores(datos, celda) {
  const declarados = datos.motivos.filter(({ IdMotivo }) => IdMotivo !== ID_NO_DECLARADO);
  return elegirMayores(declarados.map((_, indice) => celda.Motivos[indice])).map(
    (indice) => declarados[indice].IdMotivo,
  );
}

/**
 * Los servicios por personas de más; en un empate manda el orden de la spec.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros; el servicio elegido no cambia la lista.
 * @returns {{servicio: number, nombre: string, deMas: number, actual: object}[]} un elemento por servicio.
 */
export function ordenarServicios(datos, estado) {
  return datos.servicios
    .map(({ IdServicio, NombreServicio }) => {
      const { actual, previa } = leerPar(datos, { ...estado, servicio: IdServicio });
      return { servicio: IdServicio, nombre: NombreServicio, deMas: actual.Salidas - previa.Salidas, actual };
    })
    .sort((a, b) => b.deMas - a.deMas || a.servicio - b.servicio);
}

/**
 * Los servicios que llevan acción: con salidas de más y 10 salidas o más.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {object[]} hasta 3 elementos de ordenarServicios.
 */
export function elegirFoco(datos, estado) {
  return ordenarServicios(datos, estado)
    .filter(({ deMas, actual }) => deMas > 0 && actual.Salidas >= MINIMO.salidas)
    .slice(0, MAXIMO_FOCO);
}

/**
 * Los servicios en el orden de la página: primero los que llevan acción y después el resto, por su cambio. Un servicio
 * con menos de 10 salidas puede subir más que uno en foco.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {{foco: object[], resto: object[]}} las 2 partes de la lista.
 */
export function repartirServicios(datos, estado) {
  const foco = elegirFoco(datos, estado);
  const enFoco = new Set(foco.map(({ servicio }) => servicio));
  return { foco, resto: ordenarServicios(datos, estado).filter(({ servicio }) => !enFoco.has(servicio)) };
}

/**
 * El servicio que más sube, si está en foco y nadie sube tanto como él.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {number} su clave, o 0.
 */
function ubicarQuienMasSube(datos, estado) {
  const [primero, segundo] = ordenarServicios(datos, estado);
  const [foco] = elegirFoco(datos, estado);
  return foco?.servicio === primero.servicio && primero.deMas > segundo.deMas ? primero.servicio : 0;
}

/**
 * La acción de un servicio: sale del grupo mayor entre los motivos con acción y el primer año.
 * @param {object} celda - los indicadores del servicio.
 * @returns {{accion: string, responsable: string, evidencia: string, parte: number}} la acción, quien responde, su
 *   evidencia y qué parte de las salidas explica, de 0 a 1.
 */
export function elegirAccion(celda) {
  const cantidades = [...celda.Motivos.slice(0, MOTIVOS_CON_ACCION), celda.SalidasPrimerAnio];
  const mayor = ubicarMayor(cantidades);
  const { causa, accion, responsable } = ACCIONES[mayor];
  const evidencia = `${causa}: ${cantidades[mayor]} de ${celda.Salidas} salidas`;
  return { accion, responsable, evidencia, parte: cantidades[mayor] / celda.Salidas };
}

/**
 * Quién responde por un motivo, en palabras de la página.
 * @param {string|null} responsable - el de datos.json.
 * @returns {string} el texto.
 */
export function nombrarResponsable(responsable) {
  return responsable === LAS_DOS ? "RRHH y enfermería" : (responsable ?? "Sin acción directa");
}

/**
 * Lo que los filtros suman al título de un bloque.
 * @param {object} datos - de indexarDatos.
 * @param {{servicio: number, grupo: number}} estado - los filtros que cambian el bloque.
 * @returns {string} el texto con sus dos puntos, o vacío.
 */
export function nombrarFiltro(datos, { servicio, grupo }) {
  const { plural } = PERSONAL[grupo];
  if (servicio) {
    return `: ${nombrarServicio(datos, servicio)}${grupo ? `, ${plural}` : ""}`;
  }
  return grupo ? `: ${mayuscula(plural)}` : "";
}

/**
 * Una cantidad con su unidad en singular o plural.
 * @param {number} cantidad - la cantidad.
 * @param {string} singular - la unidad.
 * @returns {string} «1 salida» o «16 salidas».
 */
export function contar(cantidad, singular) {
  return `${cantidad} ${singular}${cantidad === 1 ? "" : "s"}`;
}

// Página 1

/**
 * Cuántas personas más o menos salieron que el año pasado.
 * @param {number} cambio - salidas menos las del año anterior.
 * @param {number} grupo - clave del grupo.
 * @returns {string} la frase, en minúscula.
 */
function contarCambio(cambio, grupo) {
  const { singular, plural, tantos } = PERSONAL[grupo];
  if (cambio === 0) {
    return `salieron ${tantos} ${plural} como el año pasado`;
  }
  const sentido = cambio > 0 ? "más" : "menos";
  return Math.abs(cambio) === 1
    ? `salió 1 ${singular} ${sentido} que el año pasado`
    : `salieron ${Math.abs(cambio)} ${plural} ${sentido} que el año pasado`;
}

/**
 * El titular de la página 1 con un servicio elegido.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el titular.
 */
function titularServicio(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const lugar = `En ${nombrarServicio(datos, estado.servicio)}`;
  if (actual.Salidas + previa.Salidas === 0) {
    return `${lugar} no salió nadie, igual que el año pasado`;
  }
  const cola = actual.DotacionPromedio >= MINIMO.dotacion ? `, con ${formatear(actual.Rotacion)} % de rotación` : "";
  return `${lugar} ${contarCambio(actual.Salidas - previa.Salidas, estado.grupo)}${cola}`;
}

/**
 * El titular de la página 1.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el titular.
 */
export function titularSalidas(datos, estado) {
  if (estado.servicio) {
    return titularServicio(datos, estado);
  }
  const { actual, previa } = leerPar(datos, estado);
  const cambio = actual.Salidas - previa.Salidas;
  const frase = mayuscula(contarCambio(cambio, estado.grupo));
  const [foco] = elegirFoco(datos, estado);
  if (!foco) {
    return frase;
  }
  if (cambio > 0 && ubicarQuienMasSube(datos, estado)) {
    return `${frase}, y donde más sube es ${foco.nombre}, con ${foco.deMas}`;
  }
  const nexo = cambio > 0 ? "y" : "aunque";
  return `${frase}, ${nexo} en ${foco.nombre} ${foco.deMas === 1 ? "salió" : "salieron"} ${foco.deMas} más`;
}

/**
 * El subtítulo de las salidas por servicio: quién tiene la rotación más alta.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el subtítulo.
 */
export function subtituloServicios(datos, estado) {
  const medibles = ordenarServicios(datos, estado)
    .filter(({ actual }) => actual.DotacionPromedio >= MINIMO.dotacion)
    .sort((a, b) => b.actual.Rotacion - a.actual.Rotacion || a.servicio - b.servicio);
  const { nombre, servicio } = medibles[0];
  return ubicarQuienMasSube(datos, estado) === servicio
    ? `${nombre} también tiene la rotación más alta.`
    : `La rotación más alta es la de ${nombre}.`;
}

/**
 * El subtítulo de los motivos: el más declarado y el que más sube.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el subtítulo.
 */
export function subtituloMotivos(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  if (actual.Salidas < MINIMO.salidas) {
    return "Con menos de 10 salidas no se muestran los motivos.";
  }
  const declarados = datos.motivos.filter(({ IdMotivo }) => IdMotivo !== ID_NO_DECLARADO);
  const mayores = elegirMayores(declarados.map((_, indice) => actual.Motivos[indice]));
  const esEmpate = mayores.length > 1;
  const { NombreMotivo: nombre } = declarados[mayores[0]];
  const inicio = esEmpate
    ? `Hay ${mayores.length} motivos empatados como los más declarados.`
    : `${nombre} es el motivo más declarado.`;
  if (previa.Salidas < MINIMO.salidas) {
    return `${inicio} El año pasado hubo menos de 10 salidas.`;
  }
  const cambios = declarados.map((_, indice) => actual.Motivos[indice] - previa.Motivos[indice]);
  const [alza, ...empatados] = elegirMayores(cambios);
  if (cambios[alza] <= 0 || empatados.length) {
    return inicio;
  }
  const { NombreMotivo: queSube } = declarados[alza];
  if (esEmpate) {
    return `${inicio} El que más sube es ${queSube}.`;
  }
  return alza === mayores[0]
    ? `${nombre} es el más declarado y también el que más sube.`
    : `${nombre} es el más declarado y ${queSube}, el que más sube.`;
}

// Página 2

/**
 * Quiénes ingresaron en un servicio.
 * @param {number} ingresos - cuántos, 2 o más.
 * @param {number} grupo - clave del grupo.
 * @returns {string} «los 12», «las 12 enfermeras» o «los 12 técnicos».
 */
function nombrarIngresos(ingresos, grupo) {
  return ["los", "las", "los"][grupo] + ` ${ingresos}` + (grupo ? ` ${PERSONAL[grupo].plural}` : "");
}

/**
 * El titular de la página 2 con un servicio elegido: cuenta personas, porque son pocas.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el titular.
 */
function titularIngresos(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const { grupo } = estado;
  const lugar = `en ${nombrarServicio(datos, estado.servicio)}`;
  const siguen = actual.Siguen[MES_FINAL];
  if (actual.Ingresos === 1) {
    const unico = `${["la única", "la única", "el único"][grupo]} ${PERSONAL[grupo].singular} que ingresó ${lugar}`;
    return `${siguen ? "Sigue" : "No llegó"} a los 12 meses ${unico}`;
  }
  const quienes = `${nombrarIngresos(actual.Ingresos, grupo)} que ingresaron ${lugar}`;
  if (siguen === 0) {
    return `${["Ninguno", "Ninguna", "Ninguno"][grupo]} de ${quienes} llegó a los 12 meses`;
  }
  const esComparable = Math.min(actual.Ingresos, previa.Ingresos) >= MINIMO.ingresos;
  const cola = esComparable ? `, vs ${previa.Siguen[MES_FINAL]} de ${previa.Ingresos} antes` : "";
  return `${siguen === 1 ? "Sigue" : "Siguen"} a los 12 meses ${siguen} de ${quienes}${cola}`;
}

/**
 * El titular de la página 2.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el titular.
 */
export function titularPermanencia(datos, estado) {
  if (estado.servicio) {
    return titularIngresos(datos, estado);
  }
  const { actual, previa } = leerPar(datos, estado);
  const [hoy, antes] = [actual, previa].map((celda) => Math.round(celda.PermanenciaMes12));
  const quienes = estado.grupo ? ` ${PERSONAL[estado.grupo].plural}` : "";
  const cola = hoy === antes ? "igual que el" : `vs ${antes} del`;
  return `De cada 100${quienes} que ingresan, ${hoy} siguen a los 12 meses, ${cola} grupo anterior`;
}

/**
 * El subtítulo de la permanencia: de quién habla y si alcanza para concluir.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros.
 * @returns {string} el subtítulo.
 */
export function subtituloPermanencia(datos, estado) {
  const { actual, previa } = leerPar(datos, estado);
  const ventana = nombrarVentana(estado.cierre - 100);
  if (actual.Ingresos < MINIMO.ingresos) {
    return `${SIN_CONCLUSION}. Ingresos de ${ventana}.`;
  }
  const cola = previa.Ingresos < MINIMO.ingresos ? " y no se compara" : "";
  return `${actual.Ingresos} ingresos de ${ventana}. El grupo anterior tuvo ${previa.Ingresos}${cola}.`;
}

/**
 * El subtítulo de la tabla por servicio: el tramo de antigüedad que más sube en el hospital.
 * @param {object} datos - de indexarDatos.
 * @param {object} estado - los filtros; el servicio elegido no lo cambia.
 * @returns {string} el subtítulo.
 */
export function subtituloTabla(datos, estado) {
  const { actual, previa } = leerPar(datos, { ...estado, servicio: 0 });
  const cambios = actual.Tramos.map((cantidad, indice) => cantidad - previa.Tramos[indice]);
  const [mayor, ...empatados] = elegirMayores(cambios);
  if (cambios[mayor] <= 0) {
    return "Ningún tramo de antigüedad sube vs el año pasado.";
  }
  return empatados.length
    ? `El mayor aumento se reparte entre ${empatados.length + 1} tramos, con ${contar(cambios[mayor], "salida")} más en cada uno.`
    : `El mayor aumento está en el personal ${TRAMOS[mayor]}, con ${contar(cambios[mayor], "salida")} más.`;
}

/**
 * Los días para cubrir una plaza vs el estándar del hospital.
 * @param {number} dias - promedio de días.
 * @returns {string} la frase.
 */
export function compararEstandar(dias) {
  const diferencia = conSigno(dias - ESTANDAR_DIAS);
  if (!/[+−]/.test(diferencia)) {
    return `En el estándar de ${ESTANDAR_DIAS} días`;
  }
  return `${diferencia.slice(1)} días ${diferencia.startsWith("+") ? "sobre" : "bajo"} el estándar de ${ESTANDAR_DIAS}`;
}
