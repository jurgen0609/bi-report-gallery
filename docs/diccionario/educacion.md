# Diccionario de datos: gold de educación

Gold del Instituto Politécnico Brezania, una institución ficticia: 885 alumnos de la cohorte de prueba, con su riesgo de
abandono al cierre del primer semestre. Los datos son públicos y anonimizados (UCI 697, CC BY 4.0, de una institución
de Portugal) y el nombre, la marca y las fotos son propios de la vitrina. Lo usa el reporte de
[Deserción](../../reportes/desercion-educacion/spec.md). Son 11 archivos Parquet en `gold/educacion/`, que se
reproducen con `python -m herramientas.construir_datos`.

Convenciones:

- Las probabilidades, los recalls y las métricas van con 4 decimales, `DECIMAL(9,4)`.
- Abandono es la clase positiva. `Abandona` es el resultado real: la página 1 nunca lo muestra y la página 2 lo usa
  solo en agregados (D12 de la spec).
- La capacidad es de 133 alumnos, el 15 % de 885 hacia arriba (D9). Es global: elegir una carrera filtra la lista y no
  reparte los 133.
- Un `Puesto` ordena por probabilidad, de mayor a menor; en empate, el id menor va primero.

Cada archivo nace en dbt, sobre `stg_alumno` o sobre las salidas de [`ml/desercion/`](../../ml/desercion/model_card.md)
(`datos/educacion/modelo/`), sin cambiar de nombre ni de valor, salvo `dim_alumno`, que dbt arma desde las dos.
`pruebas/integracion/test_diccionario.py` comprueba que estas tablas nombren exactamente las columnas de los Parquet.

## `dim_alumno`

885 filas, una por alumno de la cohorte de prueba. Los rasgos van como texto, con los mismos textos que la columna
`Grupo` de `hecho_grupo`. Modelo:
[educacion_dim_alumno](../../transformacion/modelos/educacion/marts/educacion_dim_alumno.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdAlumno` | `VARCHAR` | Clave del alumno, como `A0002` | `stg_alumno` |
| `CodigoCarrera` | `INTEGER` | Carrera del alumno, relacionada con `dim_carrera` | `stg_alumno` |
| `Turno` | `VARCHAR` | `diurno` o `nocturno` | `stg_alumno` |
| `Genero` | `VARCHAR` | `mujer` u `hombre` | `stg_alumno` |
| `Nacionalidad` | `VARCHAR` | `portuguesa` u `otra` | `stg_alumno` |
| `Internacional` | `VARCHAR` | `sí` o `no` | `stg_alumno` |
| `EstadoCivil` | `VARCHAR` | `soltero` u `otro` | `stg_alumno` |
| `TramoEdad` | `VARCHAR` | Edad al ingresar: `19 o menos`, `20 a 24` o `25 o más` | `stg_alumno` |
| `Beca` | `VARCHAR` | `sí` o `no` | `stg_alumno` |
| `Tema` | `VARCHAR` | Tema de la llamada: `ambos`, `estudios`, `pagos` u `otro`, según la familia de sus 3 razones (D53) | `hecho_razon` y `dim_variable` |

## `dim_carrera`

17 filas, los 17 códigos de UCI traducidos al español. Modelo:
[educacion_dim_carrera](../../transformacion/modelos/educacion/marts/educacion_dim_carrera.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `CodigoCarrera` | `INTEGER` | Código de UCI, como `9500` | Variable `Course` de UCI |
| `Carrera` | `VARCHAR` | Nombre en español | Traducción de la vitrina |
| `CarreraOriginal` | `VARCHAR` | Nombre en inglés de UCI | Variable `Course` de UCI |
| `Turno` | `VARCHAR` | `diurno` o `nocturno` | `stg_alumno` |
| `DuracionAnios` | `INTEGER` | Años de la carrera: 3, y 4 en Enfermería | Parámetros |

## `dim_tema`

4 filas fijas, con el orden en que la página 1 las dibuja. Modelo:
[educacion_dim_tema](../../transformacion/modelos/educacion/marts/educacion_dim_tema.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Tema` | `VARCHAR` | Clave: `ambos`, `estudios`, `pagos` u `otro` | Parámetros |
| `Nombre` | `VARCHAR` | Nombre que se muestra, como «Solo estudios» | Parámetros |
| `Detalle` | `VARCHAR` | Frase de apoyo del tema | Parámetros |
| `Orden` | `INTEGER` | Posición en la página, de 1 a 4 | Parámetros |

## `dim_variable`

26 filas, una por variable original del modelo (D38). Modelo:
[educacion_dim_variable](../../transformacion/modelos/educacion/marts/educacion_dim_variable.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Variable` | `VARCHAR` | Nombre de la variable en el modelo, como `pension_al_dia` | Catálogo de `ml/desercion` |
| `Etiqueta` | `VARCHAR` | Nombre para el lector, como «Beca» | Catálogo de `ml/desercion` |
| `Frase` | `VARCHAR` | Sentido en que sube el riesgo, como «sin beca» | Catálogo de `ml/desercion` |
| `Atendible` | `BOOLEAN` | Verdadero si el tutor puede actuar sobre ella; las otras son contexto (D36) | Catálogo de `ml/desercion` |
| `Familia` | `VARCHAR` | Grupo temático: avance del 1er semestre, situación económica, ingreso y otros | Catálogo de `ml/desercion` |

## `hecho_prediccion`

885 filas, una por alumno de la cohorte de prueba, predicha fuera de muestra. Su sha256 es la huella de predicciones
(C14). Modelo:
[educacion_hecho_prediccion](../../transformacion/modelos/educacion/marts/educacion_hecho_prediccion.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdAlumno` | `VARCHAR` | Alumno, relacionado con `dim_alumno` | `ml/desercion` |
| `Probabilidad` | `DECIMAL(9,4)` | Probabilidad de abandono, redondeada antes de la huella (D6) | Regresión logística |
| `Puesto` | `INTEGER` | Lugar en la lista del modelo, de 1 a 885 | Orden por `Probabilidad` |
| `EnCapacidad` | `BOOLEAN` | Verdadero en los 133 primeros del modelo | `Puesto` hasta la capacidad |
| `MarcaRegla` | `BOOLEAN` | Verdadero si la regla simple marca al alumno (D8) | Regla de `ml/desercion` |
| `PuestoRegla` | `INTEGER` | Lugar en la lista de la regla | Orden de la regla |
| `EnCapacidadRegla` | `BOOLEAN` | Verdadero en los 133 primeros de la regla | `PuestoRegla` hasta la capacidad |
| `Abandona` | `INTEGER` | Resultado real: 1 abandonó, 0 no; solo se usa en agregados | Variable `Target` de UCI |
| `MetodoLista` | `VARCHAR` | Método de la lista: `modelo` o `regla`, según el umbral de entrada (D4) | Selección de `ml/desercion` |

## `hecho_razon`

2,655 filas, las 3 razones de cada alumno (885 por 3). Modelo:
[educacion_hecho_razon](../../transformacion/modelos/educacion/marts/educacion_hecho_razon.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `IdAlumno` | `VARCHAR` | Alumno, relacionado con `dim_alumno` | `ml/desercion` |
| `Orden` | `INTEGER` | Posición de la razón, de 1 a 3 | Orden por aporte |
| `Variable` | `VARCHAR` | Variable que la origina, relacionada con `dim_variable` | `ml/desercion` |
| `Aporte` | `DECIMAL(9,4)` | Cuánto suma la variable al puntaje del alumno; vacío si la lista es de la regla | Coeficiente por valor |
| `Texto` | `VARCHAR` | La razón escrita, como «pensión no al día» | Plantillas de `ml/desercion` |
| `Atendible` | `BOOLEAN` | Verdadero si el tutor puede conversarla; si no, es contexto y va en gris (D36) | `dim_variable` |

## `hecho_captura`

300 filas, 100 percentiles por 3 métodos. Modelo:
[educacion_hecho_captura](../../transformacion/modelos/educacion/marts/educacion_hecho_captura.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Percentil` | `INTEGER` | Porcentaje de alumnos contactados, de 1 a 100 | Parámetros |
| `Metodo` | `VARCHAR` | `modelo`, `regla` o `azar` | `ml/desercion` |
| `Contactados` | `INTEGER` | Alumnos contactados: 885 por el percentil, hacia arriba (D30) | Calculada |
| `Hallados` | `DECIMAL(9,4)` | Abandonos que hay entre los contactados; con decimales en el azar (D23) | Orden de cada método |
| `Recall` | `DECIMAL(9,4)` | `Hallados` entre los 284 abandonos de la prueba | Calculada |

## `hecho_calibracion`

10 filas, un decil de probabilidad cada una. Los deciles son por posición: 89 alumnos en los deciles 1 a 5 y 88 en los 6
a 10 (D29). Modelo:
[educacion_hecho_calibracion](../../transformacion/modelos/educacion/marts/educacion_hecho_calibracion.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Decil` | `INTEGER` | Grupo de probabilidad; 1 es el de menor | Orden por probabilidad |
| `Alumnos` | `INTEGER` | Alumnos del decil | Conteo |
| `ProbabilidadMedia` | `DECIMAL(9,4)` | Probabilidad que el modelo dijo, en promedio | Promedio de `Probabilidad` |
| `TasaReal` | `DECIMAL(9,4)` | Proporción que de verdad abandonó | Promedio de `Abandona` |

## `hecho_grupo`

13 filas, un grupo por rasgo (género, nacionalidad, internacional, estado civil, edad al ingresar y beca). Modelo:
[educacion_hecho_grupo](../../transformacion/modelos/educacion/marts/educacion_hecho_grupo.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Rasgo` | `VARCHAR` | Rasgo del alumno, como `Beca` | `ml/desercion` |
| `Grupo` | `VARCHAR` | Valor del rasgo, como `sí`; es el texto de `dim_alumno` | `ml/desercion` |
| `Alumnos` | `INTEGER` | Alumnos del grupo; cada rasgo suma 885 | Conteo |
| `Abandonos` | `INTEGER` | Alumnos del grupo que abandonaron | Suma de `Abandona` |
| `EnCapacidad` | `INTEGER` | Alumnos del grupo entre los 133; suma 133 por rasgo (D33) | Conteo |
| `Recall` | `DECIMAL(9,4)` | Abandonos del grupo que caen entre los 133, sobre los abandonos del grupo | Calculada |
| `Brier` | `DECIMAL(9,4)` | Error cuadrático medio de la probabilidad en el grupo | Calculada |
| `GrupoChico` | `BOOLEAN` | Verdadero si el grupo tiene menos de 30 alumnos y su recall es poco fiable | Umbral de `ml/desercion` |

## `hecho_metrica`

129 filas: azar 28, regla 21 (sin K5, D22), logística 28, boosting 24 (sin prueba, D24) y sensibilidad 28. Son las
cifras de control C15. Modelo:
[educacion_hecho_metrica](../../transformacion/modelos/educacion/marts/educacion_hecho_metrica.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Modelo` | `VARCHAR` | `azar`, `regla`, `logística`, `boosting` o `sensibilidad` | `ml/desercion` |
| `Metrica` | `VARCHAR` | `K1`, `K2`, `K3` o `K5` de la spec | `ml/desercion` |
| `Muestra` | `VARCHAR` | `pliegue 1` a `pliegue 5`, `media de validación` o `prueba` | `ml/desercion` |
| `Valor` | `DECIMAL(9,4)` | Valor de la métrica (D27) | `ml/desercion` |

## `hecho_peso`

49 filas: 26 variables del modelo completo y 23 del de sensibilidad. Modelo:
[educacion_hecho_peso](../../transformacion/modelos/educacion/marts/educacion_hecho_peso.sql).

| Columna | Tipo | Qué es | De dónde sale |
|---|---|---|---|
| `Modelo` | `VARCHAR` | `completo` o `sensibilidad` | `ml/desercion` |
| `Variable` | `VARCHAR` | Variable original, relacionada con `dim_variable` | `ml/desercion` |
| `Peso` | `DECIMAL(9,4)` | Desviación estándar del aporte de la variable en el entrenamiento (D35) | `ml/desercion` |

## KPI y medidas

Cada KPI de la [spec, sección 5](../../reportes/desercion-educacion/spec.md#5-kpis), las tablas del gold de las que
sale y las medidas DAX del modelo de Deserción que lo calculan. La capacidad es 133 alumnos y el abandono es la clase
positiva.

| KPI | De qué tablas sale | Medidas |
|---|---|---|
| K1 PR-AUC | `hecho_metrica`: `Valor` con `Metrica` K1 | `Métrica Valor` |
| K2 Recall en la capacidad | `hecho_captura`: `Hallados` y `Recall` en el percentil 15; `hecho_metrica` | `Captura Hallados Capacidad`, `Captura Hallados`, `Captura Recall`, `Cifra Hallados Modelo`, `Cifra Hallados Regla` |
| K3 Precisión en la capacidad | `hecho_metrica`: `Valor` con `Metrica` K3 | `Métrica Valor` |
| K4 Abandono esperado en la lista | `hecho_prediccion`: `Probabilidad` de los 133 | `Cifra Abandono Esperado` |
| K5 Brier | `hecho_metrica`: `Valor` con `Metrica` K5 | `Métrica Valor` |
| K6 Calibración por decil | `hecho_calibracion` | `Calibración Alumnos`, `Calibración Probabilidad`, `Calibración Tasa Real` |
| K7 Ventaja sobre la regla | `hecho_metrica`: K2 del modelo menos K2 de la regla | `Métrica K7 Validación`, `Métrica K7 Prueba` |
| K8 Desempeño por grupo | `hecho_grupo` | `Grupo Alumnos`, `Grupo Abandonos`, `Grupo En Capacidad`, `Grupo Recall`, `Grupo Brier`, `Grupo Tasa Abandono`, `Grupo Chico`, `Grupo Hallados` |
