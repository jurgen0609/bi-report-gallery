# Spec V4: Alumnos en riesgo de abandono del Instituto Politécnico Brezania

Estado: **firmada por Jurgen** (2026-12-13), con el nombre Brezania. Es el paso R1 de la receta de cada reporte de la vitrina; el
siguiente es R2 (datos). **Enmienda M1 firmada por Jurgen** (2026-12-13): D21 a D32 fijan, antes de escribir el
código del modelo, las cifras que la versión firmada dejaba sin regla (líneas base, orden, redondeo, deciles y la rama
de respaldo). **D33, firmada el 2026-12-13** con el código escrito y la prueba sin abrir: qué cuenta `EnCapacidad`
en `hecho_grupo`. **Enmienda R3 firmada por Jurgen** (2026-12-13): D38 a D47, sobre el prototipo publicado, con el
[wireframe](diseno/wireframe.md); ninguna mueve una predicción. **D48, firmada por Jurgen** (2026-12-14) al aprobar el
plan de R4: las frases de `dim_variable`; tampoco mueve una predicción. **Enmienda R3b firmada por Jurgen** (2026-12-14):
D51 a D56, el rediseño de las 2 páginas sobre el prototipo nuevo; ninguna cifra cambia. **D57, decidida en R5**
(2026-12-15): la foto de una carrera y el tema no se suman, como en Power BI. **Enmienda del 2026-12-21 firmada por
Jurgen**: D58 a D62, las mejoras de impacto de las 2 páginas; ninguna predicción ni cifra cambia. Es el único reporte
de la vitrina con datos reales: UCI 697, con un modelo de clasificación entrenado y evaluado en el repo. Las cifras medidas salen del archivo descargado de UCI el 2026-12-13 (sección 10) y
se recalcularon por script. Esta spec fija, antes de entrenar, qué ve el modelo, cómo se elige, contra qué se mide y
cuándo entra al reporte. El plan aprobado con el pitch corto está en `docs/planes/v4-desercion.md` del cuartel.

## 1. Problema y alcance

Al cierre del primer semestre, un tutor de una institución de educación superior tiene cientos de alumnos y tiempo
para llamar a pocos. Un tercio de los que ingresan abandona antes de terminar, y casi siempre se sabe tarde. El dato
para adelantarse existe (cómo ingresó cada alumno y cómo le fue en su primer semestre), pero llega como una planilla
de notas que no dice a quién llamar primero ni por qué.

**Dentro del alcance**

- Descarga de UCI 697 con sha256, staging en dbt, un modelo de clasificación en `ml/desercion/` (líneas base,
  validación cruzada, selección, una corrida sobre la prueba, calibración, desempeño por grupo, prueba de
  sensibilidad, model card y predicciones con huella), marts y gold en Parquet con sus cifras de control, modelo de
  Power BI propio (ADR 0017) y un reporte de 2 páginas con nivel operativo.
- Un solo corte: el cierre del primer semestre. La lista del reporte es la cohorte de prueba, predicha fuera de
  muestra (D5).

**Fuera del alcance (camino de crecimiento, se documenta y no se construye)**

- Un corte por semestre con la lista del semestre vigente, predicción programada y monitoreo de deriva.
- Qué hizo el tutor con cada alumno y si la llamada funcionó: el dataset no lo trae. El modelo ordena el riesgo; no
  dice qué intervención sirve.
- Seguridad por carrera o por tutor: Publish to Web no admite RLS. En producción, roles sobre `dim_carrera`.
- Una prueba en el tiempo (entrenar con unos años y probar con el siguiente): el dataset no trae el año de ingreso
  (D19).

## 2. Institución ficticia y origen real

**Instituto Politécnico Brezania** (elegido por Jurgen en la firma, 2026-12-13). Nombre de una palabra inventada, en el
estilo de las empresas de la vitrina, sin región ni ciudad real. Monograma «B», distinto de la «P» de Plenabank y de
la «C» de Cuprandes.

Comprobación del 2026-12-13 (búsqueda web del nombre exacto, solo y con «instituto», «politécnico» o «universidad»):

| Candidato | Resultado | Estado |
|---|---|---|
| Brezania | Ninguna institución, empresa ni marca. Lo más cercano son pueblos de Eslovaquia y Eslovenia llamados Brezina o Brezje, que no se confunden | **elegido** |
| Serrabel | Ninguna coincidencia exacta; lo más cercano es la comarca de Serrablo (Huesca). Lleva «serra», palabra común en Portugal, el país del origen real | alternativa |
| Aulandia | Ninguna coincidencia exacta; lo más cercano es Aulandra, un género de plantas. Evoca «aula», pero se lee como marca infantil | alternativa |
| Vallemar | Existe Vallemar International School (La Nucía, Alicante) | descartado |
| Tesvalle | Se parece a «Tec Valles», el Instituto Tecnológico de Ciudad Valles (México) | descartado |
| Montelar | Montelavar es un pueblo de Portugal y hay un restaurante «Mordiscos Montelar» | descartado |
| Norvalle | Sin coincidencia exacta, pero se parece a Univalle (Universidad del Valle, Colombia) | descartado |
| Quintalba | Se parece a Quintela, parroquia de Portugal | descartado |
| Ribalto | Se parece al IES Francisco Ribalta (Castellón) | descartado |

Lista de términos prohibidos del autor sobre los tres que quedan: 0 coincidencias.

**Origen real.** Los datos son de alumnos de un politécnico de Portugal que ingresaron entre 2008/09 y 2018/19,
publicados por UCI con licencia CC BY 4.0. Cita de UCI: Realinho, V., Vieira Martins, M., Machado, J., & Baptista,
L. (2021). Predict Students' Dropout and Academic Success [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5MC89. El nombre ficticio es la etiqueta de la demo; el README y esta spec dicen de dónde
salen los datos y que la institución está renombrada, y la cita de UCI va al final de «¿Cómo leer?» (D61). No hay
nombres de alumnos: cada uno tiene un id sintético (D13).

## 3. Audiencia, nivel y ritmo

| Aspecto | Definición |
|---|---|
| Audiencia | Tutor o coordinador de bienestar estudiantil, en su escritorio |
| Nivel | Operativo: una lista de acción ordenada, alumno por alumno, con el motivo de cada uno |
| Ritmo | Semanal durante el segundo semestre: el tutor avanza la lista; el reporte es la foto del corte |
| Interacción | Fotos de carrera, filtros Carrera y Turno y temas de la llamada, que filtran la página 1 (D52, D53); páginas propias en el riel |
| Prueba de los 5 segundos | «¿A quién llamo primero y por qué?» se responde sin hacer un clic |

## 4. Preguntas de negocio

| # | Pregunta | Decisión que habilita | KPIs (sección 5) | Página |
|---|---|---|---|---|
| P1 | ¿A qué alumnos llamo primero? | El orden de las llamadas de la semana, dentro de la capacidad | K3, K4 | Lista de acción |
| P2 | ¿Por qué está en riesgo cada uno? | Qué ofrecer en la llamada: tutoría académica, bienestar o apoyo económico | razones (sección 8) | Lista de acción |
| P3 | Si llamo al 15 % de mayor riesgo, ¿cuántos abandonos encuentro, contra la regla simple y el azar? | Usar el modelo o quedarse con la regla | K1, K2, K7 | Desempeño del modelo |
| P4 | Cuando el modelo dice 40 %, ¿abandonan 4 de cada 10? | Cuánto creerle a la probabilidad de un alumno | K5, K6 | Desempeño del modelo |
| P5 | ¿Encuentra igual de bien a los abandonos de cada grupo? | Si la lista deja de lado a un grupo y hay que compensarlo | K8 | Desempeño del modelo |
| P6 | ¿Cuánto depende de las variables que no se sabe cuándo se midieron? | Cuánto confiar en las razones económicas | K1, K2 del modelo de sensibilidad | Desempeño del modelo |

## 5. KPIs

Cada definición cita su base pública. Donde la vitrina fija una convención propia, lo dice. Abandono es la clase
positiva (sección 6). La capacidad es 133 alumnos (D9).

| # | KPI | Definición | Fuente pública |
|---|---|---|---|
| K1 | PR-AUC | Average precision: la suma de (R_n − R_(n−1)) × P_n en cada umbral, con P y R la precisión y el recall en ese umbral. Resume la curva de precisión y recall sin interpolar | scikit-learn, `average_precision_score`; Saito y Rehmsmeier (2015) para preferirla a ROC con clases desbalanceadas |
| K2 | Recall en la capacidad | Abandonos entre los 133 de mayor riesgo / abandonos de la cohorte de prueba | Recall de scikit-learn sobre los 133 primeros; el corte en la capacidad es convención propia |
| K3 | Precisión en la capacidad | Abandonos entre los 133 / 133 | Precisión de scikit-learn sobre los 133 primeros; convención propia |
| K4 | Abandono esperado en la lista | Suma de las probabilidades de los 133: cuántos abandonos espera el modelo entre los que se llaman | Convención propia; en la página 2 se compara con K3 × 133 |
| K5 | Brier | Media del cuadrado de la diferencia entre la probabilidad y el resultado (1 abandona, 0 no), de 0 a 1 | scikit-learn, `brier_score_loss` |
| K6 | Calibración por decil | En 10 grupos de igual número de alumnos por probabilidad: probabilidad media dicha contra tasa real de abandono. Los deciles son por posición (D29): 89 alumnos en los deciles 1 a 5 y 88 en los 6 a 10 | La idea de `calibration_curve` de scikit-learn con `strategy="quantile"` y `n_bins=10`, con los grupos por posición en vez de por bordes |
| K7 | Ventaja sobre la regla | K2 del modelo menos K2 de la regla simple, en puntos porcentuales | Convención propia; es el umbral de entrada de la decisión 4 |
| K8 | Desempeño por grupo | K2 y K5 por grupo (sección 8, D11): de los abandonos del grupo, cuántos caen en los 133 | Mitchell et al. (2019): la model card reporta la evaluación desagregada por grupos |

**Cómo se calcula cada método (enmienda M1).** Cada cifra se reproduce con lo publicado y no depende de nada
arbitrario que se pueda evitar:

- **K1 se calcula con empates.** `average_precision_score` toma cada grupo de puntajes iguales como un solo umbral, así
  que K1 no depende del id. El puntaje del modelo es su probabilidad redondeada; el de la regla, su nivel y sus
  unidades aprobadas (D21).
- **Los cortes desempatan por id.** K2, K3, la captura y las listas necesitan un orden total: en empate, el id menor
  va primero.
- **El azar es la esperanza del sorteo**, no un sorteo (D23): K1 y K3 son la prevalencia de la muestra, K2 es la
  capacidad sobre el tamaño de la muestra y K5 es el Brier de una probabilidad constante igual a la prevalencia del
  entrenamiento.
- **La regla no tiene K5** (D22): no da probabilidad.

**Notación.** Gris para el contexto y un solo color de acción para los que están dentro de la capacidad. El rojo y
el verde no se usan para un alumno: la lista dice «a llamar», no «malo». Los métodos de la página 2 llevan forma
además de color: modelo con línea sólida, regla con línea discontinua y azar con línea punteada.

## 6. Corte y objetivo

- **Corte: el cierre del primer semestre** (aprobado en la guía de la vitrina, 2026-12-07). Es cuando el tutor
  todavía puede actuar y ya hay notas.
- **Objetivo binario.** UCI clasifica a cada alumno «at the end of the normal duration of the course» (3 años; 4 en
  Enfermería) como `Dropout`, `Enrolled` o `Graduate`. Abandona = `Dropout`. `Enrolled` cuenta como no abandono
  (aprobado): UCI no lo define, y se lee como «sigue matriculado al final de la duración normal».
- **Qué se sabe al corte.** Lo de la matrícula y lo del primer semestre. Las 6 variables del segundo semestre y el
  resultado final quedan fuera: usarlas sería mirar el futuro.
- **Momento ambiguo (decisión 1).** UCI no dice cuándo se miden `Debtor`, `Tuition fees up to date` y
  `Scholarship holder`, y su descripción general dice que el dataset trae «information known at the time of student
  enrollment». Entran como conocidas al corte, el supuesto va a la model card y se publica el modelo sin ellas
  (sección 8).
- **Indicadores del año.** `Unemployment rate`, `Inflation rate` y `GDP` vienen de PORDATA según Realinho et al.
  (2022), sin decir de qué año. Tienen 10 valores distintos: se leen como los del año de ingreso, conocidos al
  matricularse. Marcan la cohorte de ingreso, no su orden (D19).

## 7. Lista blanca al corte

Las features se definen una vez, como lista blanca en el código de `ml/desercion/`, no como lista negra. Una prueba
falla si entra una columna que no está aquí (C10). Nombres de `stg_alumno` en español sin tildes; el encabezado
original de la columna 5 trae un tabulador al final (`'Daytime/evening attendance\t'`) que el staging quita.

| # | Columna en UCI | `stg_alumno` | Momento | Papel |
|---|---|---|---|---|
| 1 | Marital status | `estado_civil` | matrícula | sensible, fuera (D2); grupo |
| 2 | Application mode | `modo_postulacion` | matrícula | **entra** |
| 3 | Application order | `orden_postulacion` | matrícula | **entra** |
| 4 | Course | `codigo_carrera` | matrícula | **entra**; clave de `dim_carrera` |
| 5 | Daytime/evening attendance | `turno_diurno` | matrícula | **entra**; da el filtro Turno |
| 6 | Previous qualification | `calificacion_previa` | matrícula | **entra** |
| 7 | Previous qualification (grade) | `nota_calificacion_previa` | matrícula | **entra** |
| 8 | Nacionality | `nacionalidad` | matrícula | sensible, fuera (D2); grupo |
| 9 | Mother's qualification | `escolaridad_madre` | matrícula | **entra** |
| 10 | Father's qualification | `escolaridad_padre` | matrícula | **entra** |
| 11 | Mother's occupation | `ocupacion_madre` | matrícula | **entra** |
| 12 | Father's occupation | `ocupacion_padre` | matrícula | **entra** |
| 13 | Admission grade | `nota_admision` | matrícula | **entra** |
| 14 | Displaced | `desplazado` | matrícula | **entra** |
| 15 | Educational special needs | `necesidades_especiales` | matrícula | **entra** |
| 16 | Debtor | `deudor` | ambiguo | **entra** como conocida al corte (decisión 1) |
| 17 | Tuition fees up to date | `pension_al_dia` | ambiguo | **entra** como conocida al corte (decisión 1) |
| 18 | Gender | `genero` | matrícula | sensible, fuera (D2); grupo |
| 19 | Scholarship holder | `becario` | ambiguo | **entra** como conocida al corte (decisión 1); grupo |
| 20 | Age at enrollment | `edad_ingreso` | matrícula | **entra**; grupo |
| 21 | International | `internacional` | matrícula | sensible, fuera (D2); grupo. Es idéntica a nacionalidad distinta de la portuguesa (110 = 110, C9) |
| 22 a 27 | Curricular units 1st sem (credited, enrolled, evaluations, approved, grade, without evaluations) | `unidades_acreditadas_s1`, `unidades_inscritas_s1`, `evaluaciones_s1`, `unidades_aprobadas_s1`, `nota_s1`, `unidades_sin_evaluacion_s1` | 1er semestre | **entran** |
| 28 a 33 | Curricular units 2nd sem (las mismas 6) | los mismos nombres con `_s2` | 2do semestre | futuro, fuera |
| 34 | Unemployment rate | `tasa_desempleo` | matrícula (supuesto, sección 6) | **entra** |
| 35 | Inflation rate | `tasa_inflacion` | matrícula (supuesto) | **entra** |
| 36 | GDP | `variacion_pib` | matrícula (supuesto) | **entra** |
| 37 | Target | `situacion_final` | fin de la duración normal | objetivo; `abandona` = `Dropout` |

**Cuentas.** 36 variables; salen 6 del segundo semestre y 4 sensibles: **26 entran**. El modelo de sensibilidad
quita además las 3 de momento ambiguo: **23**. Las 6 del primer semestre se usan tal cual vienen: UCI no define
«credited» ni «without evaluations», y la model card lo dice.

## 8. Modelo

Las decisiones 1 a 6 del pitch, escritas como reglas que M1 ejecuta sin elegir nada más. Todo lo que aquí no se fija
y que mueva una cifra detiene M1 y vuelve a Opus.

**Partición (decisión 5).** `train_test_split` estratificado por `abandona`, `test_size=0.2`, con la semilla
`20261213` (D17), que va también al ADR del corte y la partición. Prueba de 885 alumnos (284 abandonos) y
entrenamiento de 3,539 (1,137 abandonos) (C5). La prueba se guarda sin abrir hasta el paso 6 de abajo.

**Orden de las filas (D25).** `stg_alumno` es una vista sin orden garantizado: se lee ordenada por `id_alumno` antes
de partir. Después de partir, cada parte vuelve a ordenarse por `id_alumno`, y en ese orden entra a
`StratifiedKFold` y a cada entrenamiento. Las features entran en el orden de la lista blanca (sección 7).

**Validación cruzada.** `StratifiedKFold` de 5 pliegues, con mezcla y la misma semilla, sobre los 3,539. Cada
métrica de validación es la media de los 5 pliegues, con los 5 valores publicados. En cada pliegue, la capacidad es
el 15 % de su validación, redondeado hacia arriba con la fórmula entera de D30 (con 708 o 707 alumnos, 107).

**Preparación, ajustada dentro de cada pliegue** (en un `Pipeline`). Las nominales (`modo_postulacion`,
`codigo_carrera`, `calificacion_previa`, escolaridad y ocupación de los padres) van en one-hot, con las categorías
de menos de 20 alumnos juntas en «otra» y las no vistas ignoradas. El resto (binarias, notas, unidades, edad,
orden de postulación e indicadores del año) se estandariza. La misma preparación para los dos candidatos (D15).

**Líneas base (decisión 4).**

- Azar (D23): el valor esperado de un sorteo, calculado, sin sorteo. En la prueba, recall en la capacidad igual a
  133 / 885 = 15.03 % (C16), precisión y K1 iguales a la prevalencia (284 / 885) y K5 igual al Brier de la
  probabilidad constante 1,137 / 3,539, la prevalencia del entrenamiento. En cada pliegue, lo mismo con su
  validación y con la prevalencia de su parte de entrenamiento. En la captura, `Hallados` = Contactados × abandonos /
  alumnos, con decimales.
- Regla simple (D8): marca al alumno si aprobó menos de la mitad de las unidades inscritas del primer semestre (con
  0 inscritas, la razón vale 0) o si su pensión no está al día. En enteros (D30): `2 × aprobadas < inscritas`, o
  `inscritas = 0`. Orden: primero los que cumplen las 2 condiciones (nivel 2), después los que cumplen 1 (nivel 1) y
  al final los no marcados (nivel 0, D26); dentro de cada nivel, menos unidades aprobadas primero y, al final, el id.
  Marca a 1,270 de 4,424 (28.71 %): más que la capacidad, así que su orden decide quién entra (C8). El orden de los
  no marcados solo mueve la captura más allá de la marca y K1.
- K1 de la regla (D21): sobre su puntaje, el par (nivel, unidades aprobadas) sin el id; los alumnos con el mismo par
  forman un solo umbral. La regla no tiene K5 (D22).

**Candidatos (decisión 3, D15).** Hiperparámetros de fábrica de scikit-learn, sin búsqueda y sin rebalanceo de
clases. Versión fijada: `scikit-learn==1.9.1` (D32), la última con 2 semanas o más en PyPI al 2026-12-13; la 1.10.0
salió el 2026-12-09.

- Regresión logística con la regularización L2 de fábrica, escrita explícita como `C=1.0` (en 1.10 pasa a
  llamarse `alpha=1.0`), el solver de fábrica y `max_iter=1000`. Un aviso de convergencia hace fallar la corrida y
  detiene M1 (D32).
- `HistGradientBoostingClassifier` de fábrica (`learning_rate=0.1`, `max_iter=100`, `max_leaf_nodes=31`; sin early
  stopping, que la fábrica activa recién con más de 10,000 filas) y `random_state` con la semilla.

**Selección.** Gana la logística si su PR-AUC de validación queda a 0.02 o menos de la del boosting: con las medias
publicadas (D27), si la del boosting menos la de la logística es 0.0200 o menos. Si el boosting gana por más, M1 se
detiene antes de abrir la prueba y la forma de dar las razones vuelve a Opus y a Jurgen: la decisión 3 descarta SHAP
(D16).

**Umbral de entrada (decisión 4).** El elegido entra al reporte solo si su recall en la capacidad de validación
supera al de la regla por 5 pp o más (K7): con las medias publicadas, si la diferencia es 0.0500 o más. Si no, la
lista del reporte es la de la regla, la página 2 lo dice y la model card lo publica. `MetodoLista` queda fijado
aquí, antes de abrir la prueba (D28).

**Paradas de M1 (D16 y D32).** M1 se detiene antes de abrir la prueba y vuelve a Opus si: el boosting gana por más
de 0.02; la logística avisa de no convergencia en cualquier pliegue o en el reentrenamiento (no se cambia de solver
ni de `max_iter` sin firma); o la partición no da 885 alumnos con 284 abandonos (C5).

**Una sola corrida sobre la prueba.** El elegido se reentrena con los 3,539 y predice los 885 una vez. Esa corrida
deja su registro (fecha, commit y huella) y produce K1 a K8 del elegido, de la regla y del azar, y K1, K2, K3 y K5
del modelo de sensibilidad. El candidato que no ganó no se mide sobre la prueba (D24): se publica solo su
validación. Si M2 pide reentrenar, la prueba ya no cuenta como intacta y la model card lo dice.

**Rama de respaldo (D28).** La corrida de prueba mide siempre al elegido y a la regla, pase o no el umbral; solo
cambia qué se publica como lista. `hecho_calibracion` y el Brier de `hecho_grupo` son siempre del elegido (es el
único que da probabilidad). `EnCapacidad` y `Recall` de `hecho_grupo` son del método de la lista. Si la lista es de
la regla, K4 queda vacío y `hecho_razon` lleva las condiciones de la regla, con `Aporte` vacío.

**Calibración.** Se mide con K5 y K6, sin recalibrar: la logística da probabilidades y la página 2 muestra cuánto se
cumplen.

**Razones por alumno (D10).** El aporte de cada columna es su coeficiente por su desvío de la media del
entrenamiento, en la escala ya preparada. Los aportes se suman por variable original (las columnas one-hot de una
carrera son una razón) y quedan las 3 mayores positivas, de mayor a menor. El aporte se redondea a 4 decimales
después de sumar; cuenta como positivo si es mayor que 0 ya redondeado, y en empate va primero la variable cuyo
nombre en `stg_alumno` es menor en orden alfabético (D27). Si un alumno tiene menos de 3 aportes positivos, lleva
menos razones. Cada variable tiene un texto corto en un catálogo versionado, con el valor del
alumno: «aprobó 2 de 6 unidades del 1er semestre», «pensión no al día», «nota de admisión 102.0».

**Grupos (decisión 2, D11).** Se fijaron con las distribuciones de una sola variable, sin mirar el resultado:

| Rasgo | Grupos | Alumnos en los 4,424 |
|---|---|---|
| Género | mujer (0), hombre (1) | 2,868 y 1,556 |
| Nacionalidad | portuguesa, otra | 4,314 y 110 |
| Internacional | no, sí | 4,314 y 110 (idéntica a nacionalidad) |
| Estado civil | soltero, otro | 3,919 y 505 |
| Edad al ingresar | 19 o menos, 20 a 24, 25 o más (la mediana es 20; de 17 a 70 años) | 1,952, 1,334 y 1,138 |
| Beca | no, sí | 3,325 y 1,099 |

Un grupo con menos de 30 alumnos en la prueba se publica con la marca «grupo chico: no se concluye». Un grupo sin
abandonos en la prueba lleva `Recall` vacío, no 0 (D31). Con el reparto
de los 4,424, «otra nacionalidad» tendría unos 22 en la prueba. La model card publica los 6 rasgos; la página 2, 4
(género, nacionalidad, edad y beca): internacional repite a nacionalidad y estado civil queda en la card.

**Sensibilidad (decisión 1).** El mismo candidato elegido, con la misma preparación y las 23 variables, en
validación y en la misma corrida de prueba. Se calculan sus K1, K2, K3 y K5 (van a `hecho_metrica`); la página 2
muestra K1 y K2 junto a los del modelo completo. La lista del reporte sale del modelo completo.

**Determinismo (decisión 6).** Las probabilidades se redondean a 4 decimales con `numpy.round` antes de ordenar y
antes de la huella. El puesto ordena por probabilidad de mayor a menor y, en empate, por id. El CI compara la huella
de las predicciones en Linux con la de Windows (C14).

**Redondeo y decisiones (D27).** Todo número con decimales que sale de `ml/desercion/` se redondea a 4 decimales con
`numpy.round`: probabilidad, aporte, peso, métricas, recall, hallados del azar, probabilidad media y tasa real de
calibración. Las métricas se calculan sobre las probabilidades ya redondeadas. Cada valor de pliegue se redondea y
la media de validación es la media de esos 5 valores, redondeada. La selección y el umbral de entrada se deciden con
esas medias publicadas, para que cualquiera pueda rehacer la decisión con la model card.

**Hacia arriba, en enteros (D30).** Toda cuenta «p % de n, hacia arriba» usa `(p × n + 99) // 100` y no `ceil` sobre
un flotante: la capacidad (133), la de cada pliegue y `Contactados` de la captura.

**Deciles de calibración (D29).** Los 885 se ordenan por probabilidad de menor a mayor, con desempate por id, y se
parten con `numpy.array_split` en 10: el decil 1 es el de menor probabilidad; los deciles 1 a 5 tienen 89 alumnos y
los 6 a 10, 88. `calibration_curve` no sirve tal cual: arma los grupos por bordes de cuantil, con empates puede dar
menos de 10 y no devuelve cuántos alumnos hay en cada uno.

## 9. Hechos y grano

El modelo de datos del pitch, con dos hechos más (D18). Todo lo que el reporte muestra sale de `ml/desercion/` y de
dbt; DAX solo filtra y suma.

| Tabla | Grano | Filas esperadas | Columnas principales |
|---|---|---|---|
| `hecho_prediccion` | Alumno de la cohorte de prueba, al corte | 885 | `IdAlumno`, `Probabilidad` (4 decimales), `Puesto`, `EnCapacidad`, `MarcaRegla`, `PuestoRegla`, `EnCapacidadRegla`, `Abandona` (resultado real) y `MetodoLista` (modelo o regla, según el umbral de entrada) |
| `hecho_razon` | Alumno por razón | 2,655 como máximo (885 × 3) | `IdAlumno`, `Orden` (1 a 3), `Variable`, `Aporte`, `Texto`, `Atendible` (D36) |
| `hecho_captura` | Percentil contactado por método | 300 (100 × 3) | `Percentil` (1 a 100), `Metodo` (modelo, regla, azar), `Contactados` (885 × percentil, hacia arriba, D30), `Hallados` (entero para modelo y regla; con 4 decimales para el azar, D23), `Recall` |
| `hecho_calibracion` | Decil de probabilidad del elegido | 10 (89 alumnos en los deciles 1 a 5 y 88 en los 6 a 10, D29) | `Decil` (1 = menor probabilidad), `Alumnos`, `ProbabilidadMedia`, `TasaReal` |
| `hecho_grupo` | Rasgo por grupo | 13 | `Rasgo`, `Grupo`, `Alumnos`, `Abandonos`, `EnCapacidad`, `Recall`, `Brier`, `GrupoChico` |
| `hecho_metrica` | Modelo o método por métrica y muestra | 129: azar 28 (4 métricas × 7 muestras), regla 21 (sin K5, D22), logística 28, boosting 24 (sin prueba, D24) y sensibilidad 28 | `Modelo` (azar, regla, logística, boosting, sensibilidad), `Metrica` (K1, K2, K3, K5), `Muestra` (pliegue 1 a 5, media de validación, prueba), `Valor` (4 decimales) |
| `hecho_peso` | Variable original por modelo | 26 + 23 | `Modelo` (completo, sensibilidad), `Variable`, `Peso` (desviación estándar del aporte de la variable en el entrenamiento, D35) |
| `dim_alumno` | Alumno de la cohorte de prueba | 885 | `IdAlumno`, `CodigoCarrera`, `Turno`, y los rasgos de grupo como texto, para los grupos |
| `dim_carrera` | Carrera | 17 | `CodigoCarrera`, `Carrera` (español), `CarreraOriginal` (inglés de UCI), `Turno`, `DuracionAnios` (3; 4 en Enfermería) |
| `dim_variable` | Variable original del modelo (D38) | 26 | `Variable`, `Etiqueta` (nombra la variable), `Frase` (el sentido en que sube el riesgo: «pensión no al día»), `Atendible` (D36), `Familia` |

**Reglas de modelado**

- En `hecho_grupo`, `EnCapacidad` son los alumnos del grupo que quedan en la capacidad y suma 133 por rasgo (D33);
  `Recall` son los abandonos del grupo en la capacidad sobre los abandonos del grupo.
- La página 1 nunca muestra `Abandona`: al corte, el tutor no sabe quién abandonará (D12). La página 2 lo usa solo en
  agregados.
- La capacidad es global (D9): elegir una carrera filtra la lista, no reparte los 133 entre carreras.
- `hecho_razon` se escribe solo para el método de la lista: si la lista es de la regla, las razones son sus dos
  condiciones, con `Aporte` vacío.
- `dim_variable` sale del catálogo de `ml/desercion` y se relaciona con `hecho_razon` y `hecho_peso` por `Variable`
  (D38). La `Frase` la usan el titular de la página 1 y las razones frecuentes; la `Etiqueta`, los pesos.
- Un alumno sin unidades inscritas en el 1er semestre lleva la razón «no inscribió unidades en el 1er semestre», no
  «aprobó 0 de 0 unidades» (D47). Cambia solo `Texto`: las predicciones y C14 no se mueven.
- Rama de respaldo (D28): si la lista es de la regla, `hecho_calibracion` y el Brier de `hecho_grupo` siguen siendo
  del elegido, `EnCapacidad` y `Recall` de `hecho_grupo` son de la regla y K4 queda vacío.

**Carreras.** Los 17 códigos de UCI, traducidos, con sus alumnos (C4):

| Código | Carrera | Turno | Alumnos |
|---|---|---|---|
| 9500 | Enfermería | diurno | 766 |
| 9147 | Gestión | diurno | 380 |
| 9238 | Servicio Social | diurno | 355 |
| 9085 | Enfermería Veterinaria | diurno | 337 |
| 9773 | Periodismo y Comunicación | diurno | 331 |
| 9991 | Gestión | nocturno | 268 |
| 9670 | Gestión de Publicidad y Marketing | diurno | 268 |
| 9254 | Turismo | diurno | 252 |
| 9070 | Diseño de Comunicación | diurno | 226 |
| 171 | Diseño de Animación y Multimedia | diurno | 215 |
| 8014 | Servicio Social | nocturno | 215 |
| 9003 | Agronomía | diurno | 210 |
| 9853 | Educación Básica | diurno | 192 |
| 9119 | Ingeniería Informática | diurno | 170 |
| 9130 | Equinocultura | diurno | 141 |
| 9556 | Higiene Oral | diurno | 86 |
| 33 | Tecnologías de Producción de Biocombustibles | diurno | 12 |

El turno nocturno son exactamente las carreras 8014 y 9991 (483 alumnos). Se dictan también de día:
el reporte las muestra por nombre, como una sola carrera, y el filtro Turno las separa (D52).

## 10. Cifras de control

Se acuerdan antes de construir. Python y dbt las calculan por separado y coinciden sin tolerancia. DAX calcula las que
salen de lo que carga el modelo, que son la cohorte de prueba y las salidas del modelo (138 de 183), y también coinciden
sin tolerancia. Las 45 de los 4,424 alumnos y del entrenamiento se prueban en Python y SQL, porque el modelo semántico
no carga esas filas (D49). Son C2, C3, C4 por carrera, el entrenamiento de C5, C8 y C9, y `qa/cuadre.json` las declara
en `fuera_del_modelo`. Las de tipo
**exacta** se midieron en R1 sobre el archivo descargado y valen desde ya; las de **igualdad** se prueban en cada
corrida; las **medidas en M1** salen del modelo: M1 las congela en el manifiesto y desde ahí cuadran sin tolerancia.

| # | Cifra | Tipo | Valor | Derivación |
|---|---|---|---|---|
| C1 | Archivo | exacta | ZIP de 533,344 bytes, sha256 `e90e55fd65ec462ae283ebeb2cca409319e3460ed898d8754f62fb35cc83a65d`; `data.csv` de 533,230 bytes, sha256 `3ef126de5cefff26eb11fbb4237f1a1401cb64b488e2f1d598c23cedeb4c45ae` | Descarga del 2026-12-13. R2 fija el sha256 y el CI falla si UCI cambia el archivo |
| C2 | Forma | exacta | 4,424 filas, 37 columnas, 0 celdas vacías, separador `;` | `data.csv` |
| C3 | Clases | exacta | Graduate 2,209 (49.93 %), Dropout 1,421 (32.12 %), Enrolled 794 (17.95 %); abandona 1,421, no abandona 3,003 | `Target` |
| C4 | Carreras | exacta | 17, de Enfermería (766) a Biocombustibles (12) | Tabla de la sección 9 |
| C5 | Partición | exacta | Prueba 885 (284 abandonos, 601 no); entrenamiento 3,539 (1,137 y 2,402) | 20 % hacia arriba y reparto estratificado (284.26 y 600.74). M1 lo comprueba con la versión fijada |
| C6 | Capacidad | exacta | 133 | 15 % de 885 = 132.75, hacia arriba (D9), en enteros: (15 × 885 + 99) // 100 (D30) |
| C7 | Lista blanca | exacta | 26 variables en el modelo; 23 en el de sensibilidad | Sección 7 |
| C8 | Regla simple | exacta | Marca a 1,270 de 4,424 (28.71 %): 1,028 aprobaron menos de la mitad (180 con 0 inscritas), 528 con la pensión no al día, 286 con las 2 | D8, sin mirar el resultado |
| C9 | Grupos | exacta | Tabla de grupos de la sección 8; internacional = nacionalidad distinta de la portuguesa en los 4,424 | Una variable a la vez |
| C10 | Prueba de fuga | igualdad | | Las features del modelo son exactamente las 26 de la lista blanca: ninguna `_s2`, ni `situacion_final`, ni sensible. La prueba se ve fallar con una columna del segundo semestre agregada a propósito |
| C11 | Partición estable | igualdad | | Los 885 ids de la prueba son los mismos en cada corrida y en Windows y Linux (huella de la lista ordenada) |
| C12 | Sumas del gold | igualdad | | `hecho_calibracion` suma 885 alumnos, con 89 en los deciles 1 a 5 y 88 en los 6 a 10; cada rasgo de `hecho_grupo` suma 885; al percentil 100 los 3 métodos hallan 284 (recall 1); en el percentil 15, `Contactados` es 133 y el `Recall` de cada método es igual a su K2 de prueba en `hecho_metrica`; `EnCapacidad` y `EnCapacidadRegla` suman 133 cada una |
| C13 | Abandono esperado | igualdad | | K4 igual en Python, SQL y DAX: la suma de las 133 probabilidades redondeadas |
| C14 | Huella de predicciones | igualdad | | El sha256 del Parquet de predicciones es el mismo en Linux y en Windows (decisión 6) |
| C15 | Métricas del modelo | medida en M1 | | Las 129 filas de `hecho_metrica`: K1, K2, K3 y K5 por pliegue, media de validación y prueba, salvo K5 de la regla (D22) y el boosting en la prueba (D24); K6 y K8 de la prueba. Valores a 4 decimales (D27). Se congelan en el manifiesto |
| C16 | Azar | exacta | Recall en la capacidad de 15.03 % | 133 / 885 |

## 11. Páginas

Marca Brezania en oscuro, superficie plana y riel compacto con ícono y nombre por página («Lista» y «Modelo», ADR 0027),
lienzo de 1920 × 1080; la navegación de Power BI va apagada (ADR 0016). La cabecera lleva el nombre de la página y el
del reporte, un filete y el titular. Debajo, los filtros Carrera y Turno, solo en la página 1 (D44, D52), y el corte.
Arriba a la derecha, «¿Cómo leer?» y, en la página 1, «Restablecer filtros». Pie: «Página N de 2» e «Información al
cierre del 1er semestre» (D61). Cifras con coma de miles y punto decimal, un decimal como máximo bajo 100 y ninguno desde
100 (D62); la probabilidad, con 1 decimal (D41). Cada título nombra lo que muestra y la conclusión va en el subtítulo
(D60). Posiciones, titulares y cifras de referencia: el [wireframe](diseno/wireframe.md).

**Página 1. Lista de acción (D54).** El tutor trabaja en su escritorio y su decisión es a quién llamar, alumno por alumno.

- Titular de hallazgo con cuántos llamar y la razón más común que se puede conversar, como frase, en 90 caracteres como
  máximo (D51): «133 alumnos por llamar esta semana, y 124 de ellos aprobaron pocas unidades».
- «Alumnos por riesgo»: un punto por alumno, los 885 en orden de riesgo, con los 133 a llamar encendidos. Al filtrar,
  los demás se apagan sin moverse.
- «Llamadas por carrera»: con foto, todas y las 4 con más alumnos a llamar (D52), y la nota de las otras.
- «Temas de la llamada»: los 133 en 3 temas que no se cruzan (D53); un tema y una foto no se suman (D57). Debajo, el
  abandono esperado (K4) y los abandonos que encuentra la lista frente a la regla simple, 126 contra 115 (D34).
- «Lista de llamadas»: en orden de riesgo, con puesto, id, carrera, riesgo, qué conversar y, aparte y en gris, el
  contexto (D36).
- Sin el resultado real (D12).

**Página 2. Desempeño del modelo (D56, D60).** Responde P3 a P6 con toda la muestra de prueba, sin filtros (D44). El
titular dice qué grupo queda fuera (D58): «De los 284 abandonos, la lista encuentra 126, pero solo 18 de los 70 de 19
años o menos».

- «Abandonos encontrados por método»: cuántos de los 284 encuentra cada método con 133 llamadas (K2), un punto por
  abandono, y la ventaja sobre la regla en las dos muestras (K7, D34).
- «Abandonos encontrados según llamadas»: la curva de captura completa.
- «Riesgo estimado vs abandono real»: en 10 grupos (K6).
- «Abandonos encontrados por grupo»: género, nacionalidad, estado civil, edad y beca (K8, D42), con la marca de grupo
  chico y los encontrados sobre los del grupo («3 de 16»). El grupo al que más abandonos le faltan para llegar al ritmo
  del total va en color y con su acción (D59).
- «Datos con más peso en el puntaje»: los 12 pesos mayores del modelo (D35), con las variables de fecha dudosa marcadas y
  lo que encuentra sin ellas.

**Overlays.** Solo «¿Cómo leer?», con marcadores numerados por página (D55); al final, la cita de UCI con su licencia y,
en la página 1, los créditos de las fotos (D61). Van como texto, no como enlaces: el HTML Content no abre pestañas nuevas
en el servicio (verificado en R5). No hay panel de origen ni cifras de control en el reporte: viven en la spec, en la
model card y en `qa/`.

Si el modelo no pasa el umbral de entrada, las dos páginas quedan con la regla como método de la lista y el titular
de la página 2 lo dice.

## 12. Decisiones

D1 a D7 son las del pitch aprobado el 2026-12-13 (plan de V4). D8 a D20 son de esta spec. D21 a D32 son de la
enmienda M1, firmada el 2026-12-13 antes de escribir el código del modelo y sin mirar ningún resultado. D33 se firmó
el 2026-12-13, antes de abrir la prueba. D34 a D37 son de la revisión M2, firmada el 2026-12-13 con la prueba ya
abierta: por eso ninguna mueve una predicción. D38 a D47 son de la firma de R3, el 2026-12-13, sobre el prototipo
publicado, D48 es de la aprobación del plan de R4, el 2026-12-14, y D49 y D50 son de la sesión 3 de R4, firmadas por
Jurgen el 2026-12-14: tampoco mueven una predicción. D58 a D62 son del rediseño que Jurgen firmó el 2026-12-21.

| # | Decisión | Alternativa descartada | Por qué |
|---|---|---|---|
| D1 | `Debtor`, `Tuition fees up to date` y `Scholarship holder` entran como conocidas al corte, con el supuesto en la model card y el modelo sin ellas publicado | Sacarlas sin medir | Se pierde la señal económica, que el tutor sí puede atender, sin saber cuánto pesaba |
| D2 | Género, nacionalidad, internacional y estado civil fuera del modelo; edad y beca quedan; desempeño por grupo publicado para todos | Usarlos todos | El tutor no puede actuar sobre ellos y la lista quedaría marcada por quién es el alumno |
| D3 | Logística contra boosting; gana la logística a 0.02 o menos de PR-AUC; razones de coeficiente por desvío; sin SHAP | SHAP sobre el boosting | Otra dependencia pesada y razones aproximadas, para una mejora que puede no existir con 4,424 filas |
| D4 | PR-AUC y recall al 15 %; líneas base azar y regla; el modelo entra con 5 pp o más sobre la regla | Exactitud o ROC-AUC | Con clases desbalanceadas premian acertar a los que no abandonan |
| D5 | 80/20 estratificada con semilla; CV de 5 pliegues en el 80 %; la prueba se abre una vez y es la lista | Predicciones fuera de pliegue de los 4,424 | Mezcla el modelo que se eligió con el que se evaluó |
| D6 | Probabilidades a 4 decimales antes de la huella; el CI la compara | Huella sobre los flotantes crudos | El último bit cambia entre sistemas |
| D7 | `operativo` oscuro, monograma y pestañas propias; página 1 lista de acción (O3), página 2 «Cómo decide el modelo» | Abrir con el muro de sala (O2) | El muro se lee a distancia; aquí la decisión es a quién llamar, alumno por alumno |
| D8 | Regla simple: menos de la mitad de las unidades aprobadas o pensión no al día, con el orden de la sección 8 | «Pocas unidades» como un número fijo de unidades | Las carreras inscriben distinto número de unidades; la mitad vale para todas. La regla marca 28.71 %, más que la capacidad: sin orden, la regla no tiene recall en la capacidad |
| D9 | Capacidad global de 133, el 15 % de la prueba redondeado hacia arriba | Una capacidad por carrera | La capacidad es del tutor, no de la carrera; repartirla cambia el método que se evalúa |
| D10 | Razones sumadas por variable original, las 3 mayores positivas, con texto de un catálogo | Por columna one-hot | Una carrera partida en 17 columnas daría razones como «no es de Turismo» |
| D11 | Grupos fijados antes de entrenar, edad en 3 tramos, mínimo de 30 alumnos en la prueba para concluir | Tramos elegidos después de ver el desempeño | Elegir el corte de edad mirando el recall es buscar el resultado. Con 22 alumnos, un abandono mueve el recall varios puntos |
| D12 | La página 1 no muestra quién abandonó | Mostrar el resultado en la lista | El tutor no lo sabe al corte; mostrarlo convierte la lista en una respuesta y no en una decisión |
| D13 | Id sintético por la fila del archivo (A0001 a A4424), sin nombres | Nombres inventados | Un nombre hace que la lista parezca de personas reales (riesgo del pitch) |
| D14 | **Reemplazada por D52.** Un chip Carrera agrupado por turno | Dos chips, Carrera y Turno | El turno nocturno son exactamente 2 carreras: dos chips repiten el mismo filtro y pueden dejar una combinación vacía |
| D15 | Hiperparámetros de fábrica, sin búsqueda ni rebalanceo, con la misma preparación para los dos | Búsqueda en rejilla dentro de la CV | Con 3,539 filas, la búsqueda sobreajusta la validación que decide el desempate; el rebalanceo descalibra la probabilidad que lee el tutor |
| D16 | Si el boosting gana por más de 0.02, M1 se detiene antes de abrir la prueba y vuelve a Opus | Dar las razones del boosting con otro método | La decisión 3 descarta SHAP; elegir otro método sin firma cambiaría lo aprobado |
| D17 | Semilla `20261213`, la fecha de la spec | Otra semilla probada | Como banca y minería, la semilla es una fecha del proyecto y no se busca |
| D18 | Dos hechos más: `hecho_metrica` y `hecho_peso` | Escribir las métricas en el DAX | La página 2 muestra pesos y sensibilidad; en el gold se prueban y se cuadran (C15) |
| D19 | Partición al azar, con la limitación declarada | Partición en el tiempo | El dataset no trae el año de ingreso: los indicadores del año marcan la cohorte, pero no su orden |
| D20 | R1 midió solo distribuciones de una variable y el conteo de clases | Medir la regla o los grupos contra el resultado | Si la regla y los grupos se eligen mirando el abandono, la línea base deja de ser independiente |
| D21 | K1 de la regla sobre su puntaje (nivel y unidades aprobadas), sin el id: los empates forman un solo umbral | AP sobre el orden completo, con el id | El id es arbitrario: movería K1 sin razón. Quedarse con los 3 niveles tiraría el desempate que D8 ya fijó |
| D22 | La regla no publica K5 | Brier de su marca 0/1 | La regla no da probabilidad; ese Brier mide otra cosa y se leería como comparable con el del modelo |
| D23 | El azar es la esperanza de un sorteo: K1 y K3 = prevalencia, K2 = capacidad / tamaño, K5 = Brier de la prevalencia del entrenamiento; `Hallados` con decimales | Sortear con la semilla | La línea base tiene valor esperado exacto; un sorteo agrega varianza y otra semilla |
| D24 | El boosting se mide solo en validación | Medirlo también en la prueba, como referencia | Es una segunda mirada a la prueba que invita a reabrir la selección (D5) |
| D25 | Filas ordenadas por `id_alumno` antes y después de partir; features en el orden de la lista blanca | Confiar en el orden de lectura | `stg_alumno` es una vista sin `ORDER BY`: DuckDB no garantiza el orden y la partición depende de él |
| D26 | Los no marcados por la regla van al final, con el mismo desempate | Otro criterio para ellos | Sería una segunda regla sin firma; solo mueve la captura más allá de la marca y K1 |
| D27 | Todo número con decimales del modelo a 4 decimales; métricas sobre probabilidades redondeadas; selección y umbral con las medias publicadas; empate de aportes por nombre | Redondear solo probabilidad, aporte y peso | Con flotantes crudos, la selección y el umbral podrían cambiar en el último bit entre Windows y Linux, y nadie podría rehacer la decisión con la model card |
| D28 | `MetodoLista` se fija en validación; la prueba mide siempre al elegido y a la regla; calibración y Brier por grupo son del elegido | Definir la rama de respaldo si llega a pasar | Definirla después de ver el resultado sería elegir con la prueba a la vista |
| D29 | Deciles por posición, con `numpy.array_split` (89 y 88 alumnos) | Bordes de cuantil de `calibration_curve` | Con empates, los bordes pueden dar menos de 10 grupos, y la función no devuelve cuántos alumnos hay en cada uno |
| D30 | «Hacia arriba» en enteros, `(p × n + 99) // 100`; la mitad de la regla como `2 × aprobadas < inscritas` | `ceil` sobre un flotante | Con 15 % y estos tamaños da lo mismo, pero solo por suerte del binario: 0.07 × 100 da 7.000000000000001 y `ceil` lo sube a 8. La fórmula entera no depende de eso |
| D31 | Un grupo sin abandonos en la prueba lleva `Recall` vacío | Recall 0 | Sin abandonos el recall no existe; un 0 se leería como que el modelo falló con ese grupo |
| D32 | `scikit-learn==1.9.1` con `C=1.0`; M1 se detiene si la logística no converge o si la partición no da 885 y 284 | Cambiar de solver o de `max_iter` sobre la marcha | Un ajuste hecho en la corrida, sin firma, es una decisión de modelado tomada con datos a la vista |
| D33 | `EnCapacidad` de `hecho_grupo` cuenta los alumnos del grupo en la capacidad | Contar solo sus abandonos en la capacidad | El nombre significa lo mismo que en `hecho_prediccion`; el recall del grupo ya va en `Recall` |
| D34 | La página 1 da la ventaja sobre la regla en la prueba, como abandonos hallados (126 contra 115), y la de validación en texto menor; la página 2 da K7 en las dos muestras | Mostrar solo K7 de validación en la página 1 | La lista es de la cohorte de prueba, y ahí la ventaja (3.88 pp) queda bajo el umbral de 5. Dar solo la de validación (6.16) sería elegir la cifra favorable. El umbral no se reaplica: decidió con la validación, antes de abrir la prueba |
| D35 | `Peso` es la desviación estándar del aporte de la variable en el entrenamiento | Suma del valor absoluto de sus coeficientes | La suma crece con el número de categorías: la carrera salía primera (9.09) y las unidades aprobadas octavas, aunque encabezan la lista de 99 de los 133. La desviación del aporte es la misma cantidad que da las razones, y en una variable estandarizada coincide con el coeficiente |
| D36 | Cada razón lleva `Atendible`: 11 variables atendibles (las 6 académicas del 1er semestre, pensión, deudor, beca, desplazado y necesidades especiales) y 15 de contexto; la página 1 pinta las de contexto en gris | Quitar las de contexto de las razones o del modelo | Quitarlas escondería qué mueve el puntaje y cambiaría D10; sacarlas del modelo pide reentrenar con la prueba ya abierta |
| D37 | M2 no reentrena ni recalibra: los recall bajos de becarios y de 19 años o menos y el desvío de los deciles 7 y 8 se publican con su explicación | Reservar capacidad por grupo o recalibrar | Las dos cambian la lista o las probabilidades después de abrir la prueba. Los desvíos de calibración son de 1.9 errores estándar, de signo opuesto; reservar capacidad es una decisión de la institución |
| D38 | `dim_variable` con 26 filas (`Variable`, `Etiqueta`, `Frase`, `Atendible`, `Familia`), del catálogo de `ml/desercion`; R4 la materializa en el gold y el cuadre la compara. `Frase` dice el sentido del riesgo («Pensión no al día»): la usan el titular y las razones frecuentes | Etiqueta neutra en todas partes | «Pensión al día» como razón de riesgo se lee al revés |
| D39 | **Reemplazada por D54.** Dirección B: lista en las columnas 1 a 3 desde y 156; 3 cifras apiladas en la columna 4 (a llamar, K4 y hallados 126 contra 115 con K7 de validación en texto menor) y razones frecuentes; corte y cohorte solo en la cabecera | Dirección A, cifras arriba de la lista | La lista gana 2 filas a la vista y el corte no se repite |
| D40 | **Reemplazada por D51.** Titular de la página 1 con el motivo más común. Con un filtro de nombre largo suelta primero el abandono esperado, que ya da la tarjeta, y después el motivo | Cortar el titular con puntos suspensivos | Un titular cortado pierde la cifra que le da sentido |
| D41 | Probabilidad con 1 decimal; «más de 99.9 %» si redondea a 100, y «menos de 0.1 %» si redondea a 0 (hoy no hay ninguno) | 4 decimales, como en el gold | El tutor lee un porcentaje; 99.97 % no cambia la decisión |
| D42 | Grupos con 5 rasgos (género, nacionalidad, estado civil, edad y beca), sin «internacional», con hallados «3 de 16», tasa de abandono, recall con la raya de toda la cohorte y Brier | Los 6 rasgos | Internacional repite nacionalidad (C9) |
| D43 | **Reemplazada por D54.** Pie izquierdo acortado: «Fuente: UCI 697 (Realinho et al., 2021), CC BY 4.0. Alumnos reales y anónimos, 2008/09 a 2018/19; institución renombrada.» El origen completo, con Portugal, queda en el overlay de origen | El texto de la §11 tal cual | Pasa por debajo de «Página 1 de 2» |
| D44 | La página 2 no lleva filtros (D52 reemplazó el chip): mide al modelo en toda la cohorte | Chip en las 2 páginas | K2 por carrera, con 3 a 160 alumnos, no concluye, y el chip sugeriría que sí |
| D45 | **Reemplazada por D52.** El panel del chip permite elegir un turno completo, además de cada carrera; la marca de cada opción dice «13 a llamar de 160» | Solo carreras | El turno nocturno es una pregunta real del tutor y son 2 carreras |
| D46 | **Reemplazada por D56.** Página 2 en 4 paneles de 900 × 426: captura (modelo sólido, regla discontinua, azar punteado, capacidad en el color de acción, K7 en las 2 muestras), calibración con la tabla de deciles, grupos, y los 12 pesos mayores con la sensibilidad (las 3 variables ambiguas marcadas) | Los 26 pesos | Los 14 menores suman poco y no entran a 24 px por fila |
| D47 | R4 cambia el texto de la razón cuando el alumno no inscribió unidades: «no inscribió unidades en el 1er semestre» en vez de «aprobó 0 de 0 unidades» (25 alumnos, 1 en la capacidad). Cambia solo el texto de `hecho_razon`, no las predicciones ni C14 | Dejar el texto del catálogo | «0 de 0» se lee como un error |
| D48 | `Frase` de las 26 variables en `ml/desercion/catalogo.py`, con el sentido medido en que sube el riesgo; en una nominal, «… con más riesgo», porque la categoría del alumno es la de más riesgo. A las 5 de R3 se suman 21, y cambian 5 nombres de razones frecuentes y 3 titulares (Educación Básica, Equinocultura y Biocombustibles) | La etiqueta en minúscula en las 21 | «Evaluaciones en el 1er semestre» como razón de riesgo no dice si el riesgo sube con pocas o con muchas |
| D49 | Las 45 cifras de los 4,424 alumnos y del entrenamiento (C2, C3, C4 por carrera, C5 del entrenamiento, C8 y C9) se prueban en Python y SQL, y `qa/cuadre.json` las declara en `fuera_del_modelo`. El cuadre falla si una cifra del manifiesto no está en `cifras` ni en `fuera_del_modelo`, y vale para todos los reportes | Una tabla de los 4,424 en el gold y en el modelo | Ningún visual la usa (ADR 0009 y 0013), el BPA la marcaría y metería en el modelo el resultado de 3,539 alumnos de entrenamiento en un reporte que no muestra el resultado (D12). Contar una tabla cargada solo para contarla no agrega un camino independiente |
| D50 | La probabilidad en texto (D41) se redondea a la mitad hacia arriba sobre sus 4 decimales, en enteros: `textoProbabilidad` de `comun.js` calcula `diezmilesimas = Math.round(p * 10000)` y `decimas = Math.floor((diezmilesimas + 5) / 10)`. El DAX no cambia: `FORMAT` reduce a 15 dígitos significativos antes de redondear y da la mitad hacia arriba en las 885 filas. El caso del puesto 139 (`A2822`, 0.8865, «88.7 %») queda fijado en el cuadre. En R5 la regla se extiende a los datos de la página 2 que llegan con 4 decimales (recall, tasa de abandono y probabilidad media): `porcentajeDato` de `comun.js`, con 2 casos que el producto en coma flotante daba distintos (el recall de «soltero», 0.4145, «41.5 %», y la probabilidad media del grupo 8, 0.8845, «88.5 %») | Redondear el producto en coma flotante: 9 de 885 diferían del modelo por 0.1 (el prototipo redondeaba 88.64999999999999) | El resultado dependería del binario y no de una regla (misma razón que D30), y el cuadre ya usa `ROUND_HALF_UP` (ADR 0014). Ninguna está en la capacidad ni es la primera de una opción del chip, así que ningún titular cambia |
| D51 | Titulares de 90 caracteres como máximo. Página 1: «{n} alumnos a llamar {alcance}; {m} con {razón corta}», con la razón más común de las atendibles; si no entra, solo el sujeto. Página 2: lo que encuentra el modelo contra la regla | La razón más común a secas | Puede ser de contexto, que no ayuda en la llamada (con D40, Equinocultura decía «carrera con más riesgo») |
| D52 | Carrera se elige con fotos (todas y las 4 con más alumnos a llamar) o con los filtros Carrera y Turno bajo el titular, sobre la tabla `Carrera`. Gestión y Servicio Social son una fila con sus 2 turnos. «Restablecer filtros» limpia todo con un marcador (ADR 0025) | El chip con panel sobre `SelectorCarrera` | El chip escondía las carreras detrás de un clic y mostraba Gestión dos veces |
| D53 | Tema de la llamada: cada alumno queda en uno solo según sus 3 razones. Estudios, si alguna es de la familia «Avance del 1er semestre»; pagos, si alguna es de «Situación económica»; estudios y pagos, si tiene de las dos. Con el gold, 76, 52 y 5, que suman 133. Filtra los puntos y la lista, no las cifras. Vive en su propia tabla, relacionada con `Alumno` | Las razones más frecuentes, una por una | Un alumno tiene hasta 3 razones: las barras no sumaban 133 y no decían cuántas conversaciones de cada tipo hay. «Solo estudios» no afirma que el alumno esté al día en sus pagos |
| D54 | Página 1: un punto por alumno a todo el ancho y, debajo, carreras, temas y lista. Superficie plana y riel compacto (ADR 0027). Pie con la fuente acortada | La lista en 3 columnas con 3 tarjetas de cifras (D39) | Con tarjetas y barras se parecía al reporte de Comercial. El punto muestra de un vistazo cuántos son 133 de 885 y dónde cae cada filtro |
| D55 | «¿Cómo leer?» con marcadores numerados en cada bloque y el panel de 440 px a la derecha: 4 en la página 1 y 5 en la página 2 | Un panel con 7 secciones | El lector ubica cada explicación en la página |
| D56 | Página 2 en 5 bloques: franjas de 284 puntos por método, curva completa en cantidad de alumnos, riesgo dicho contra lo que pasó, grupos y pesos. Las medidas técnicas y la tabla de 10 grupos pasan al panel de origen | 4 paneles con sus tablas al costado (D46) | El tutor lee alumnos, no puntos porcentuales; quien revisa el modelo encuentra las medidas en el origen |
| D57 | La foto de una carrera y el tema no se suman: elegir uno suelta el otro, como hace Power BI con la selección de dos visuales. Para ver un tema dentro de una carrera, la carrera se elige en el filtro Carrera, que convive con el tema. El prototipo hace lo mismo | La foto en un estado propio, con una tabla desconectada; o sumar con Ctrl+clic | Una tabla desconectada también se elige con una selección, y se suelta igual al hacer clic en otro visual: solo un filtro convive con una selección. Ctrl+clic sí suma foto y tema en el servicio (verificado en R5), pero no se descubre solo: la ayuda de «De qué trata la llamada» lo dice. El filtro Carrera ya da el cruce, verificado en el servicio en R5 |
| D58 | El titular de la página 2 dice qué grupo queda fuera: «De los 284 abandonos, la lista encuentra 126, pero solo 18 de los 70 de 19 años o menos». La comparación con la regla pasa al subtítulo del primer panel | El modelo contra la regla (D51) | La ventaja sobre la regla ya está decidida (D4); el hueco en los más jóvenes es lo que pide una acción |
| D59 | El grupo en foco es al que más abandonos le faltan para encontrarse al ritmo del total, entre los de 30 alumnos o más (D11): 13 en 19 años o menos, 8 en 20 a 24 y 4 en becarios. Va en color y con su acción: «Dar un seguimiento aparte a este grupo.» | El de menor porcentaje, o el de más abandonos sin encontrar | El menor porcentaje es de los becarios, con 16 abandonos. Sin encontrar, los 3 tramos de edad casi empatan (52, 53 y 53). La acción no promete cupos: reservarlos lo decide la institución (D37) |
| D60 | La página 2 se llama «Desempeño del modelo» y todo título nombra lo que muestra («Abandonos encontrados por método»); la conclusión va en el subtítulo | Títulos en forma de pregunta (D56) | Estándar de títulos de la vitrina del 2026-12-21 |
| D61 | Riel con ícono y nombre, cabecera con página, reporte, filete y titular, y pie con «Información al cierre del 1er semestre». Salen «Origen y cifras de control» y la fuente del pie; la cita de UCI y los créditos de las fotos van al final de «¿Cómo leer?» | Mantener el panel de origen (D43, D55) | El tutor no lee cifras de control; las licencias CC BY piden la cita, y ahí sigue a la vista |
| D62 | Un decimal bajo 100 y ninguno desde 100 en todo el reporte: K4 se lee 129, los pesos y la ventaja sobre la regla bajan de 2 decimales a 1, y las notas y el PIB dentro de una razón siguen la misma regla | Los decimales de R3b | Estándar de cifras de la vitrina del 2026-12-21. La reconstrucción cambia el formato en `ml/desercion/catalogo.py`; las predicciones no se mueven |

## 13. Fuentes consultadas el 2026-12-13

- UCI Machine Learning Repository, «Predict Students' Dropout and Academic Success» (id 697): variables, clases «at
  the end of the normal duration of the course», partición 80/20 que usaron sus autores, cita y licencia CC BY 4.0:
  https://archive.ics.uci.edu/dataset/697/predict+students+dropout+and+academic+success. La tabla de variables se
  leyó en parte; el resto de las codificaciones sale del artículo.
- Realinho et al. (2022). «Predicting Student Dropout and Academic Success». Data, 7(11), 146: códigos de carrera (tabla A4), codificación de género (1 hombre, 0 mujer), duración de
  3 años (4 en Enfermería), años 2008/09 a 2018/19 e indicadores de PORDATA: https://www.mdpi.com/2306-5729/7/11/146.
  No dice cuándo se miden deudor, pensión y beca, ni de qué año son los indicadores.
- scikit-learn 1.10.0: `average_precision_score`, `brier_score_loss`, `train_test_split`, `calibration_curve`,
  `HistGradientBoostingClassifier` y `LogisticRegression` (en 1.10, `C` pasa a `alpha`):
  https://scikit-learn.org/stable/api/index.html. La documentación de `train_test_split` no dice si el 20 % se
  redondea hacia arriba; M1 lo comprueba con la versión fijada (C5). La versión fijada es 1.9.1 (PyPI, publicada el
  2026-09-10; consultado el 2026-12-13): la 1.10.0 todavía no cumple las 2 semanas (D32).
- Mitchell, M., Wu, S., et al. (2019). «Model Cards for Model Reporting». FAT* '19: https://arxiv.org/abs/1810.03993
- Saito, T., & Rehmsmeier, M. (2015). «The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating
  Binary Classifiers on Imbalanced Datasets». PLoS ONE 10(3): e0118432: https://doi.org/10.1371/journal.pone.0118432
