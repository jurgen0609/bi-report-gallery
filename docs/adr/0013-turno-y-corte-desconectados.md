# ADR 0013: el turno y la hora de corte son una tabla desconectada

- Estado: aceptada
- Fecha: 2026-12-08
- Tramo: V2 Operaciones, R4

## Contexto

El reporte de Operaciones se lee «a una hora de corte de un turno»: lo acumulado hasta esa hora, el estado de cada
equipo en ese minuto y, a la vez, las series de las 12 horas del turno y la comparación con los otros turnos de la
misma letra. Un segmentador sobre las dimensiones de turno u hora recortaría esas series y esas comparaciones.
Además, el wireframe firmado exige que el DAX dé los mismos valores que el prototipo en las 12 horas de corte del
turno de referencia y los de dbt en los otros 26 turnos, con celdas de texto y filas identificadas por varias
columnas.

## Decisión

- **`Corte`, tabla desconectada en M**, con una fila por turno y hora de corte (324). Las medidas leen la selección;
  sin una selección válida usan el turno de referencia y la hora 7 (14:00 en el A, 02:00 en el B).
- **Las dimensiones conectadas sirven para ejes y filas.** La selección llega a los hechos con `TREATAS` desde
  `Corte`. No hay segmentadores sobre dimensiones conectadas.
- **El DAX filtra lo que dbt ya calculó** al corte (`EstadoCorte`, `Accion`) y acumula lo demás. El ciclo medio usa
  la columna calculada `Ciclo[FinVuelta]`, y la lista de eventos, `Causa[EsDeEvento]`.
- **Tres fuentes de lo esperado** en `qa/cuadre.json`: el manifiesto, `datos.json` del prototipo y `qa/turnos.json`,
  que sale de las mismas consultas firmadas con una vista temporal que cambia el turno de referencia.
- **Clave compuesta y celdas de texto** en el cuadre: la consulta devuelve `Codigo`, `Obtenido` y `Texto`.
- **Evidencia con una cifra por línea**, para que un cambio se lea en el diff.
- **Empate de la mejor hora:** gana la hora más temprana, igual que `ARG_MAX` en la ventana de DuckDB. Medido el
  2026-12-08: ninguno de los 324 cortes tiene empate hoy.
- **El modelo carga solo lo que usa.** Quedan fuera `Ciclo[FechaHoraFinDescarga]`, `Estado[Lugar]`,
  `EstadoCorte[FechaHoraCorte]` (la hora del corte sale de `Corte`) y `EstadoCorte[FechaHoraFinPrevisto]`.

Excepciones del BPA, como anotación en el objeto:

| Regla | Dónde | Motivo |
|---|---|---|
| `INTEGER_FORMATTING` | medidas de texto y `PA Fecha Hora Corte` | no son enteros |
| `PROVIDE_FORMAT_STRING_FOR_MEASURES` | medidas de texto | un texto no lleva formato |
| `USE_THE_DIVIDE_FUNCTION_FOR_DIVISION` | dos medidas | el denominador es una constante |
| `MODEL_SHOULD_HAVE_A_DATE_TABLE` | modelo | el eje de tiempo es turno y hora, sin inteligencia de tiempo |
| `MINIMIZE_POWER_QUERY_TRANSFORMATIONS` | partición de `Corte` | el producto de turnos y horas se arma al cargar |
| `REMOVE_REDUNDANT_COLUMNS_IN_RELATED_TABLES` | fechas de `Estado` | son del estado, no del turno |

## Alternativas

- Segmentador sobre `Turno` y `Hora`: obliga a deshacer el filtro en cada serie y comparación, y un visual que lo
  olvide queda recortado sin error.
- Calcular en DAX el estado al corte y las reglas de acción: duplica la lógica que dbt ya prueba.
- Cuadrar solo el turno de referencia: una medida que ignore la selección pasaría con la capa en verde.
- Ocultar las medidas de texto: sin visuales todavía, el BPA las toma por medidas sin uso.

## Consecuencias

El cuadre exige 12,804 cifras sin tolerancia, con el redondeo del [ADR 0014](0014-redondeo-del-cuadre.md); un cambio
del TMDL, del prototipo o de sus datos vuelve a exigir la medición. Para las páginas: las horas del turno A y del B
no se cruzan, así que al pasar de un turno A a uno B con una hora del A elegida el modelo cae en la hora 7, y el
selector de hora tiene que mostrar solo las horas del turno elegido.
