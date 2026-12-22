// Propósito : escribe lo que concluye el reporte: el titular de cada página, el foco que va en color, las llamadas del
//             lunes y los subtítulos que dependen de los datos.
// Entradas  : las filas de avance de datos.json y el estado de los filtros.
// Salidas   : funciones puras que devuelven textos y los nombres en foco.

import { PRODUCTOS, ZONAS, celda, entero, esCero, estaBajoMeta, formatear, porcentaje, rangoSemana } from "./comun.js";

const LARGO_MAXIMO_TITULAR = 90;
const MAXIMO_LLAMADAS = 2;

/**
 * Lo que le faltó a una fila para su meta de la semana.
 * @param {object} fila - fila de avance.
 * @returns {number} los millones que faltaron; negativo si los pasó.
 */
function calcularFalta(fila) {
  return fila.MetaCorte - fila.Monto;
}

/**
 * Un monto en millones para una frase, sin contar un cero.
 * @param {number} valor - el monto, positivo.
 * @returns {string} el monto con su unidad.
 */
function enMillones(valor) {
  return esCero(valor) ? "menos de 0.1 M" : `${formatear(valor)} M`;
}

/**
 * Elige la primera variante que entra en el titular.
 * @param {string[]} variantes - de la más completa a la más corta.
 * @returns {string} la elegida, o la última si ninguna entra.
 */
function elegirVariante(variantes) {
  return variantes.find((texto) => texto.length <= LARGO_MAXIMO_TITULAR) ?? variantes[variantes.length - 1];
}

// Foco

/**
 * Lo que abre el siguiente nivel de los filtros: las zonas o, con una zona elegida, los productos.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @returns {{nombre: string, fila: object}[]} una fila por zona o producto; vacío con los dos elegidos.
 */
function abrirDesglose(datos, estado, semana) {
  if (estado.zona && estado.producto) {
    return [];
  }
  const nombres = estado.zona ? PRODUCTOS : ZONAS;
  return nombres.map((nombre) => ({
    nombre,
    fila: estado.zona
      ? celda(datos, "avance", semana.Clave, estado.zona, nombre)
      : celda(datos, "avance", semana.Clave, nombre, estado.producto),
  }));
}

/**
 * Quiénes explican la falta: uno si tiene la mitad o más, dos si la suman juntos y ninguno si está repartida.
 * @param {{nombre: string, fila: object}[]} atrasados - los que no llegaron, del que más le falta al que menos.
 * @param {number} falta - la falta de todo el filtro.
 * @returns {string[]} los nombres.
 */
function explicarFalta(atrasados, falta) {
  let suma = 0;
  for (const [indice, { fila }] of atrasados.slice(0, 2).entries()) {
    suma += calcularFalta(fila);
    if (suma >= falta / 2) {
      return atrasados.slice(0, indice + 1).map(({ nombre }) => nombre);
    }
  }
  return [];
}

/**
 * Los nombres que explican la falta, con su preposición: «en Lima Centro y Centro», «por Empresas e Hipotecario».
 * @param {string[]} nombres - uno o dos.
 * @param {boolean} esZona - si son zonas.
 * @returns {string} el texto.
 */
function enlazarNombres(nombres, esZona) {
  const preposicion = esZona ? "en" : "por";
  if (nombres.length === 1) {
    return `${preposicion} ${nombres[0]}`;
  }
  const [primero, segundo] = nombres;
  // Con «Lima Sur y Este» en la lista, repetir la preposición separa los 2 nombres.
  if (nombres.some((nombre) => nombre.includes(" y "))) {
    return `${preposicion} ${primero} y ${preposicion} ${segundo}`;
  }
  return `${preposicion} ${primero} ${/^h?i/i.test(segundo) ? "e" : "y"} ${segundo}`;
}

// Titular de la página 1

/**
 * De quién habla el titular: la red, la zona, el producto o el producto de una zona.
 * @param {object} estado - estado de la URL.
 * @returns {string} el nombre.
 */
function nombrarAlcance(estado) {
  if (estado.zona && estado.producto) {
    return `${estado.producto} de ${estado.zona}`;
  }
  return estado.zona || estado.producto || "la red";
}

/**
 * Titular de un año sin meta: quién desembolsó más.
 * @param {object} avance - fila de avance de los filtros.
 * @param {object} estado - estado de la URL.
 * @param {{nombre: string, fila: object}[]} desglose - el siguiente nivel de los filtros.
 * @returns {string} el titular.
 */
function titularSinMeta(avance, estado, desglose) {
  const total = `${formatear(avance.Monto)} M`;
  if (!desglose.length) {
    return `${nombrarAlcance(estado)} desembolsó ${total} en la semana`;
  }
  const [mayor] = [...desglose].sort((a, b) => b.fila.Monto - a.fila.Monto);
  const rol = estado.zona ? "el producto" : "la zona";
  const alcance = nombrarAlcance(estado);
  const monto = `${formatear(mayor.fila.Monto)} M de ${total}`;
  return elegirVariante([
    `${mayor.nombre} fue ${rol} con más desembolsos de ${alcance} en la semana: ${monto}`,
    `${mayor.nombre} sumó más que ${estado.zona ? "ningún producto" : "ninguna zona"} en la semana: ${monto}`,
  ]);
}

/**
 * Titular de una meta cumplida, con el que quedó atrás si lo hay.
 * @param {object} avance - fila de avance de los filtros.
 * @param {object} estado - estado de la URL.
 * @param {{nombre: string, fila: object}[]} atrasados - los que no llegaron, del que más le falta al que menos.
 * @returns {string} el titular.
 */
function titularCumplido(avance, estado, atrasados) {
  const alcance = nombrarAlcance(estado);
  const sobra = -calcularFalta(avance);
  const ventaja = esCero(sobra) || sobra < 0 ? "con lo justo" : `con ${formatear(sobra)} M de más`;
  let cierre = "";
  if (atrasados.length) {
    cierre = `, aunque a ${atrasados[0].nombre} le faltaron ${enMillones(calcularFalta(atrasados[0].fila))}`;
  } else if (!estado.zona || !estado.producto) {
    cierre = estado.zona ? " y ningún producto atrás" : " y ninguna zona atrás";
  }
  return elegirVariante([
    `Meta de la semana cumplida en ${alcance}, ${ventaja}${cierre}`,
    `Meta semanal cumplida en ${alcance}, ${ventaja}${cierre}`,
    `Meta de la semana cumplida en ${alcance}, ${ventaja}`,
  ]);
}

/**
 * Titular de una meta que no se alcanzó: cuánto faltó y quién lo explica.
 * @param {object} avance - fila de avance de los filtros.
 * @param {object} estado - estado de la URL.
 * @param {number} atrasados - cuántas zonas o productos no llegaron.
 * @param {string[]} foco - los que explican la falta.
 * @returns {string} el titular.
 */
function titularConFalta(avance, estado, atrasados, foco) {
  const falta = enMillones(calcularFalta(avance));
  if (estado.zona && estado.producto) {
    const inicio = `${estado.producto} llegó al ${porcentaje(avance.AvancePct)} de su meta`;
    return elegirVariante([
      `${inicio} de la semana en ${estado.zona}, y le faltaron ${falta}`,
      `${inicio} semanal en ${estado.zona}, y le faltaron ${falta}`,
    ]);
  }
  const sujeto = `A ${nombrarAlcance(estado)} le faltaron ${falta}`;
  const motivo = foco.length
    ? `, sobre todo ${enlazarNombres(foco, !estado.zona)}`
    : `, repartidos entre ${atrasados} ${estado.zona ? "productos" : "zonas"}`;
  return elegirVariante([
    `${sujeto} para su meta de la semana${motivo}`,
    `${sujeto} para su meta semanal${motivo}`,
    `${sujeto} para su meta de la semana`,
  ]);
}

/**
 * Titular de la página 1 y lo que va en color: las zonas o los productos que nombra.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {object} avance - fila de avance de los filtros.
 * @returns {{titular: string, foco: string[]}} el titular y el foco.
 */
export function leerSemanaMetas(datos, estado, semana, avance) {
  const desglose = abrirDesglose(datos, estado, semana);
  if (!semana.ConMeta) {
    return { titular: titularSinMeta(avance, estado, desglose), foco: [] };
  }
  const atrasados = desglose
    .filter(({ fila }) => estaBajoMeta(fila))
    .sort((a, b) => calcularFalta(b.fila) - calcularFalta(a.fila));
  if (!estaBajoMeta(avance)) {
    return {
      titular: titularCumplido(avance, estado, atrasados),
      foco: atrasados.slice(0, 1).map(({ nombre }) => nombre),
    };
  }
  const foco = explicarFalta(atrasados, calcularFalta(avance));
  return { titular: titularConFalta(avance, estado, atrasados.length, foco), foco };
}

// Llamadas del lunes

/**
 * Qué cambió frente al año pasado en un cruce de zona y producto: las operaciones o, si no bajaron, el monto promedio.
 * @param {object} fila - fila de avance del cruce.
 * @returns {string} la frase.
 */
function explicarCambio(fila) {
  const operaciones = `${entero(fila.Operaciones)} ${fila.Operaciones === 1 ? "operación" : "operaciones"}`;
  if (fila.Operaciones < fila.OperacionesPy) {
    return `Cerró ${operaciones} vs ${entero(fila.OperacionesPy)} del año pasado.`;
  }
  const promedio = formatear((1000 * fila.Monto) / fila.Operaciones);
  const promedioPy = formatear((1000 * fila.MontoPy) / fila.OperacionesPy);
  if (fila.Monto < fila.MontoPy && promedio !== promedioPy) {
    return `Su monto promedio fue de ${promedio} K vs ${promedioPy} K del año pasado.`;
  }
  return "Creció vs el año pasado, pero no alcanzó su meta.";
}

/**
 * Las llamadas del lunes: los cruces de zona y producto a los que más les faltó, dentro de los filtros.
 * @param {object} datos - datos.json.
 * @param {object} estado - estado de la URL.
 * @param {object} semana - la semana elegida.
 * @param {object[]} semanas - las semanas cerradas hasta la elegida.
 * @returns {{titulo: string, motivo: string, bajoMeta: boolean[]}[]} hasta 2 llamadas, con el resultado de cada semana.
 */
export function armarLlamadas(datos, estado, semana, semanas) {
  const zonas = estado.zona ? [estado.zona] : ZONAS;
  const productos = estado.producto ? [estado.producto] : PRODUCTOS;
  return zonas
    .flatMap((zona) =>
      productos.map((producto) => ({ zona, producto, fila: celda(datos, "avance", semana.Clave, zona, producto) })),
    )
    .filter(({ fila }) => estaBajoMeta(fila))
    .sort((a, b) => calcularFalta(b.fila) - calcularFalta(a.fila))
    .slice(0, MAXIMO_LLAMADAS)
    .map(({ zona, producto, fila }) => ({
      titulo: `${zona}, por ${producto}: faltaron ${enMillones(calcularFalta(fila))}`,
      motivo: explicarCambio(fila),
      bajoMeta: semanas.map((otra) => estaBajoMeta(celda(datos, "avance", otra.Clave, zona, producto))),
    }));
}

// Titular de la página 2

/**
 * Titular de la página 2: en cuántas de las semanas mostradas se alcanzó la meta y cuál fue la última.
 * @param {{semana: object, fila: object}[]} cerradas - las semanas cerradas, de la más antigua a la elegida.
 * @param {object} estado - estado de la URL; el producto es el del selector.
 * @returns {string} el titular.
 */
export function armarTitularTendencia(cerradas, estado) {
  let sujeto = estado.zona || estado.tprod || "La red";
  if (estado.zona && estado.tprod) {
    sujeto = `${estado.tprod} en ${estado.zona}`;
  }
  const ventana = `últimas ${cerradas.length} semanas`;
  if (!cerradas[0].semana.ConMeta) {
    const montos = cerradas.map(({ fila }) => fila.Monto);
    const rango = `entre ${formatear(Math.min(...montos))} M y ${formatear(Math.max(...montos))} M`;
    return elegirVariante([
      `${sujeto} desembolsó ${rango} por semana en las ${ventana}`,
      `${sujeto} desembolsó ${rango} por semana`,
    ]);
  }
  const cumplidas = cerradas.filter(({ fila }) => !estaBajoMeta(fila));
  if (!cumplidas.length) {
    return `${sujeto} no alcanzó su meta en ninguna de las ${ventana}`;
  }
  if (cumplidas.length === cerradas.length) {
    return `${sujeto} alcanzó su meta en cada una de las ${ventana}`;
  }
  const inicio = `${sujeto} alcanzó su meta en ${cumplidas.length} de las ${ventana}`;
  const ultima = rangoSemana(cumplidas[cumplidas.length - 1].semana);
  return elegirVariante([`${inicio}, la${cumplidas.length === 1 ? "" : " más reciente,"} del ${ultima}`, inicio]);
}
