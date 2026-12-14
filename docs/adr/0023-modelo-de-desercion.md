# ADR 0023: El modelo de Deserción carga la cohorte de prueba y cuadra 138 de sus 183 cifras

- Estado: aceptada
- Fecha: 2026-12-14
- Tramo: V4 Deserción, R4

## Contexto

El prototipo firmado de Deserción (R3) muestra la lista de acción de los 885 alumnos de la cohorte de prueba, con su
probabilidad, sus razones y el panel de cómo decide el modelo. El modelo semántico tiene que dar sin tolerancia las
mismas cifras que `datos.json` (ADR 0014) y las del manifiesto del generador (45) y de `ml/desercion` (138).

El reporte no muestra el resultado de los 4,424 alumnos ni el del entrenamiento (D12), y ningún visual los usa
(ADR 0009 y 0013). Las 45 cifras del generador salen de esos 4,424 y las 2 del entrenamiento de C5 de los 3,539.

## Decisión

- **Tablas.** El PBIP carga `Prediccion`, `Razon`, `Captura`, `Calibracion`, `Grupo`, `Metrica`, `Peso`, `Alumno`,
  `Carrera` y `Variable`. Las relaciones son de muchos a uno, en una sola dirección: `Prediccion` y `Razon` a `Alumno`,
  `Alumno` a `Carrera`, `Razon` y `Peso` a `Variable`. `Captura`, `Calibracion`, `Grupo` y `Metrica` quedan sueltas.
  Para cruzar `Prediccion[EnCapacidad]` hacia `Razon` se usa `TREATAS` sobre `IdAlumno`, nunca una relación
  bidireccional. La capacidad de 133 sale de `Prediccion[EnCapacidad]` y no se recalcula (D9).
- **`dim_variable` del catálogo.** `ml/desercion/catalogo.py` guarda `Etiqueta`, `Frase`, `Familia` y `Atendible` de las
  26 variables, y de ahí salen el gold y el prototipo: una sola fuente para el prototipo y el DAX (D38, D48).
- **Chip Carrera.** `SelectorCarrera` es una tabla calculada desconectada, con una fila por opción y carrera (34 en
  total, el turno nocturno con 2 y el diurno con 15), en el orden de `filtros.js`. Las medidas de la página 1 aplican
  `TREATAS( VALUES( SelectorCarrera[CodigoCarrera] ), Carrera[CodigoCarrera] )`; las de la página 2 no leen el selector
  (D44).
- **Rama de respaldo (D28).** Las medidas leen `MetodoLista`. La rama de la regla está escrita según D28 y el
  wireframe, pero ningún dato la ejerce: no entra al cuadre.
- **Cuadre con 2 manifiestos.** `qa/cuadre.json` lee el manifiesto del generador y, en `adicionales`, el de
  `ml/desercion`, además del prototipo y las referencias escritas a mano (titulares, marcas del chip y la probabilidad
  en texto de los puestos 1, 133, 139 y 885). Un código repetido entre manifiestos es error.
- **Cifras fuera del modelo (D49).** Las 45 cifras de los 4,424 alumnos y del entrenamiento (C2, C3, C4 por carrera,
  C5 del entrenamiento, C8 y C9) se prueban en Python (`generadores/educacion/cifras.py`) y en SQL
  (`educacion_cifras.sql`, con la prueba dbt `educacion_cifras_firmadas`). `qa/cuadre.json` las declara en
  `fuera_del_modelo`, con su motivo. `cuadre_modelo.py` exige que todo código de los manifiestos esté en `cifras` o
  en `fuera_del_modelo`, y en uno solo, y que cada código declarado fuera exista en el manifiesto. La regla vale para
  todos los reportes: Comercial declara `c14_fechas_invalidas`. El DAX cuadra las otras 138 de 183.
- **Probabilidad en texto (D50).** Se redondea a la mitad hacia arriba sobre sus 4 decimales, en enteros. El DAX no
  cambia, porque `FORMAT` reduce a 15 dígitos significativos antes de redondear y da la mitad hacia arriba en las 885
  filas. `textoProbabilidad` de `comun.js` calcula `Math.floor( ( Math.round( p * 10000 ) + 5 ) / 10 )`, así que el
  prototipo y el modelo dan el mismo texto en los 885 puestos. El puesto 139 (`A2822`, 0.8865, «88.7 %») queda en las
  referencias del cuadre.

## Excepciones del BPA

Las declara la anotación `BestPracticeAnalyzer_IgnoreRules` del objeto. Todo lo demás pasa sin excepción.

| Objeto | Regla | Motivo |
|---|---|---|
| `Captura`, `Calibracion`, `Grupo`, `Metrica`, `Medidas`, `SelectorCarrera` | `ENSURE_TABLES_HAVE_RELATIONSHIPS` | Son sueltas a propósito: ningún visual las cruza con otra tabla, `Medidas` solo aloja medidas y el selector es desconectado (ADR 0013). |
| `SelectorCarrera` | `REDUCE_USAGE_OF_CALCULATED_TABLES` | Es la tabla puente de las 34 opciones del chip: no existe en el gold y se arma desde `Carrera`. |
| `Alumno` | `SNOWFLAKE_SCHEMA_ARCHITECTURE` | `Alumno` cuelga de `Carrera` y de él cuelgan `Prediccion` y `Razon`: es la cadena que pide el filtro por carrera. |
| Claves de relación de texto: `Alumno`, `Prediccion`, `Razon`, `Peso` y `Variable` | `RELATIONSHIP_COLUMNS_SHOULD_BE_OF_INTEGER_DATA_TYPE` | `IdAlumno` y `Variable` son texto en el gold, como en Comercial. |
| `Razon[Atendible]` | `REMOVE_REDUNDANT_COLUMNS_IN_RELATED_TABLES` | La columna está en `Razon` y en `Variable`: el prototipo la lee de cada una. |
| `Medidas[Columna1]` | `UNNECESSARY_COLUMNS` | La tabla de medidas necesita una columna, oculta. |
| Modelo | `MODEL_SHOULD_HAVE_A_DATE_TABLE` | Una sola cohorte en un solo corte: no hay fechas que ordenar. |
| Medidas de texto | `INTEGER_FORMATTING`, `PROVIDE_FORMAT_STRING_FOR_MEASURES` | No son números: el texto trae su propio formato. |
| Medidas de 2 o 4 decimales | `INTEGER_FORMATTING` | No son enteros. |

## Alternativas

- Una tabla de los 4,424 alumnos en el gold y en el modelo: ningún visual la usa y el BPA la marcaría. Además mete en
  el modelo el resultado de 3,539 alumnos de entrenamiento, en un reporte que no muestra el resultado. C2 (37 columnas)
  seguiría sin poder calcularse, y contar una tabla cargada solo para contarla no agrega un camino independiente.
- Dejar las 45 fuera del cuadre sin declararlas, como pasaba: la exclusión era silenciosa y nada avisaba si una cifra
  nueva del manifiesto quedaba sin probar.
- Redondear el producto en coma flotante en el prototipo: 9 de 885 probabilidades diferían del modelo por 0.1 (el
  prototipo redondeaba 88.64999999999999), y el resultado dependería del binario y no de una regla (misma razón que
  D30). El cuadre ya usa `ROUND_HALF_UP`.
- Cambiar el DAX para igualar al prototipo: el DAX ya daba la regla correcta.

## Consecuencias

- Las 138 cifras de `ml/desercion`, las 226 del prototipo y las referencias cuadran sin tolerancia con el modelo.
- Una cifra nueva en un manifiesto rompe la capa `cuadre_modelo` hasta que se cuadra o se declara en
  `fuera_del_modelo`, en todos los reportes.
- R5 pone en el overlay de origen cuántas cifras de cada C calcula el modelo (C4 2 de 19, C5 2 de 4) y dice «Python y
  SQL (D49)» en C2, C3, C8 y C9.
- La rama de respaldo de D28 no se ejerce: si el modelo cambia y la usa, hay que agregarla al cuadre.
