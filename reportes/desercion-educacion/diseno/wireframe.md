# Wireframe del reporte: alumnos en riesgo del Instituto Politécnico Brezania

Estado: **firmado por Jurgen** (2026-12-13, R3 de V4 Deserción), sobre el prototipo publicado. Cada página responde
preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las cifras de referencia
son las del [prototipo](prototipo.html), que las lee del gold con `herramientas/extraer_prototipo.py` y las cuadra sin
tolerancia con los 2 manifiestos: el del generador (`generadores/educacion/manifiesto.json`) y el del modelo
(`ml/desercion/manifiesto.json`). Cuadran 226 de 226 cifras. Con la firma entraron a la spec D38 a D47.

## Lienzo y chrome comunes

Plantilla `operativo` de layout-toolkit con el tema operativo, modo oscuro, 1920x1080 con grilla de 12 px, y el
monograma «B». El chrome sale de [chrome/spec.json](chrome/spec.json) y es igual en las 2 páginas salvo la pestaña
activa:

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Cabecera | y 0 a 84 | monograma «B», título «Alumnos en riesgo», subtítulo «Instituto Politécnico Brezania. Cohorte de prueba», pestañas, chip Carrera, «¿Cómo leer?», corte y cohorte | monograma, título, subtítulo y pestañas con la activa marcada | botones sobre las pestañas, el chip con su panel, el botón de ayuda, y el corte y la cohorte |
| Pestañas | «Lista de acción» x 471.9, w 139; «Cómo decide el modelo» x 618.9, w 207.2; y 18, h 40 | navegación propia, con la marca de la activa | las dos pestañas y la marca | la acción de navegar a la página, que conserva el filtro |
| Chip Carrera | hueco de la cabecera, x 1161.2, y 24, 180 x 36; solo en la página 1 (D44) | rótulo «Carrera», valor («Todas», la carrera o «Turno nocturno») y flecha | nada | el chip y su panel, por bookmark |
| «¿Cómo leer?» | x 1353.2, y 24, 134.8 x 36 | icono y texto | nada | el botón, que abre su overlay |
| Corte y cohorte | x 1512, y 10, 360 x 64 | «Corte: Cierre del 1er semestre» y «Cohorte de prueba: 885 alumnos». Es el único lugar del corte (D39) | nada | los dos datos |
| Titular | x 48, y 96, 1824 x 36 | titular de hallazgo de la página, en una línea | nada | el titular, desde una medida |
| Contenido | x 48, y 156, 1824 x 876 (hasta y 1032) | los visuales, sobre la grilla de [zonas.json](chrome/salida/zonas.json): 4 columnas de 438 px (x 48, 510, 972 y 1434) con canaleta de 24 | nada | todo |
| Pie | y 1044 a 1080 | a la izquierda, la fuente y «Página n de 2»; a la derecha, en x 1440, y 1046, 432 x 26, «Origen y cifras de control» y «Corte: Cierre del 1er semestre» | fuente y número de página | el enlace al overlay y el corte |

La fuente del pie es la de D43: «Fuente: UCI 697 (Realinho et al., 2021), CC BY 4.0. Alumnos reales y anónimos,
2008/09 a 2018/19; institución renombrada.» El origen completo, con Portugal, queda en el overlay de origen. La
navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)); el panel
del chip es un bookmark ([ADR 0015](../../../docs/adr/0015-selector-en-panel-y-navegacion-propia.md)).

Reglas comunes:

- **Capacidad global** (D9): 133 llamadas, el 15 % de los 885. Elegir una carrera filtra la lista, no reparte las 133
  entre carreras.
- **Chip Carrera** (D14, D44, D45): solo en la página 1; la página 2 mide al modelo en toda la cohorte. Su panel se
  abre debajo del chip (x 1161.2, y 68, 460 px de ancho), con la cabecera «Carrera, por turno. La capacidad de 133 es
  de toda la cohorte». Opciones: «Todas las carreras», y cada turno seguido de sus carreras, de más a menos alumnos.
  El turno completo se puede elegir. Cada opción lleva su marca: todas, «133 a llamar de 885»; turno diurno, «109 a
  llamar de 788»; turno nocturno, «24 a llamar de 97»; Enfermería, «13 a llamar de 160». Una carrera elegida manda
  sobre el turno, porque cada carrera tiene uno solo. La carrera nocturna lleva el turno en su nombre: «Gestión
  (nocturno)», «Servicio Social (nocturno)».
- **Probabilidad** (D41): con 1 decimal; «más de 99.9 %» si redondea a 100 y «menos de 0.1 %» si redondea a 0 (hoy no
  hay ninguno).
- **Notación** (sección 5 de la spec): un solo color de acción (`accion`) para los que están dentro de la capacidad y
  gris (`principal`) para el resto; las razones de contexto van en gris con la etiqueta «contexto» (D36). Sin rojo ni
  verde para un alumno. En la página 2, modelo en línea sólida, regla en discontinua y azar en punteada. Colores solo
  de `diseno/operativo/tokens.json`.
- **Sin resultado real en la página 1** (D12). La página 2 usa `Abandona` solo en agregados.

## Página 1. Lista de acción (dirección B, D39)

Preguntas: P1 (¿a qué alumnos llamo primero?) y P2 (¿por qué está en riesgo cada uno?).

Titular (D40), según el filtro del chip. El **sujeto** es «133 a llamar esta semana» sin filtro, y con filtro «{n} de
los 133 a llamar son de {carrera}» o «son del turno {turno}», con «es» si n es 1. Después vienen el abandono esperado
y el motivo más común entre los a llamar del filtro, con la `Frase` de su variable (D38). El titular entra en una
línea de 125 caracteres como máximo, y se elige la primera variante que entra:

1. «{Sujeto}, con unos {K4 en entero} abandonos esperados; motivo más común: {Frase} ({alumnos con esa razón} de {a
   llamar})». Si K4 es menor que 1: «menos de 1 abandono esperado».
2. Sin el abandono esperado, que ya da la tarjeta 2: «{Sujeto}; motivo más común: {Frase} ({n} de {a llamar})».
3. Sin el motivo: «{Sujeto}, con unos {K4} abandonos esperados».
4. Si ninguna entra, solo el sujeto.

Si el filtro no tiene a nadie en la capacidad: «Ninguno de los 133 a llamar es de {filtro}: su alumno de mayor riesgo
está en el puesto {puesto}, con {probabilidad}». Hoy no ocurre: la carrera con menos tiene 1.

Ejemplos con el gold (largo entre paréntesis):

- Sin filtro, variante 2 (la 1 mide 133): «133 a llamar esta semana; motivo más común: pocas unidades aprobadas en el
  1er semestre (124 de 133)» (100). Responde la pregunta principal sin un clic (prueba de los 5 segundos); el abandono
  esperado, 128.8, está en la tarjeta 2.
- Enfermería, variante 2: «13 de los 133 a llamar son de Enfermería; motivo más común: pocas unidades aprobadas en el
  1er semestre (13 de 13)» (114).
- Turno nocturno, variante 2: «24 de los 133 a llamar son del turno nocturno; motivo más común: pocas unidades
  aprobadas en el 1er semestre (22 de 24)» (119).
- Diseño de Animación y Multimedia, variante 2: «1 de los 133 a llamar es de Diseño de Animación y Multimedia; motivo
  más común: pensión no al día (1 de 1)» (106).
- Gestión de Publicidad y Marketing, variante 3: «8 de los 133 a llamar son de Gestión de Publicidad y Marketing, con
  unos 8 abandonos esperados» (94).
- Educación Básica, variante 2: «12 de los 133 a llamar son de Educación Básica; motivo más común: carrera con más
  riesgo (11 de 12)» (99).
- Equinocultura, variante 1: «8 de los 133 a llamar son de Equinocultura, con unos 8 abandonos esperados; motivo más
  común: carrera con más riesgo (7 de 8)» (125, el límite).
- Tecnologías de Producción de Biocombustibles, variante 2: «1 de los 133 a llamar es de Tecnologías de Producción de
  Biocombustibles; motivo más común: mayor edad al ingresar (1 de 1)» (123).

| Bloque | Posición | Visual | Tecnología | KPI | Referencia, sin filtro |
|---|---|---|---|---|---|
| Lista ordenada por riesgo | x 48, y 156, 1362 x 876 (columnas 1 a 3) | cabeza con el alcance y la leyenda; tabla de los alumnos del filtro en orden de riesgo: puesto, id, carrera, probabilidad con su barra de 72 px, razón 1, razón 2 y razón 3, en el orden del modelo, hasta en 2 líneas. Las filas en la capacidad en `accion`, el resto en gris, y la línea «Fin de la capacidad: 133 a llamar. Desde aquí, la semana siguiente» después del último a llamar | HTML Content | K4, razones (sección 8) | «885 alumnos de la cohorte de prueba; los 133 primeros, a llamar». Puesto 1: A0475, Turismo, más de 99.9 %, «aprobó 0 de 5 unidades del 1er semestre», «pensión no al día», contexto «escolaridad de la madre: desconocida». Puesto 133: A2405, Enfermería, 89.8 %. Puesto 885: A4340, 0.1 % |
| A llamar esta semana | x 1434, y 156, 438 x 120 | cifra grande y la línea de alcance; con filtro, «A llamar esta semana, {filtro}» y «de sus {n} alumnos; la capacidad es de toda la cohorte» | HTML Content | capacidad (C6) | 133, «el 15 % de mayor riesgo de los 885 de la cohorte». Enfermería: 13 de sus 160 |
| Abandono esperado entre ellos | x 1434, y 300, 438 x 120 | cifra con 1 decimal y «la suma de sus probabilidades» | HTML Content | K4 | 128.8 (C13: 128.8157). Enfermería: la suma de sus 13 probabilidades |
| Abandonos hallados en la prueba | x 1434, y 444, 438 x 156 | «Abandonos hallados entre los 133, en la prueba»: hallados del modelo contra los de la regla; K7 de validación en texto menor (D34). Con filtro: «De toda la cohorte: el chip no la filtra» | HTML Content | K2, K7 | 126 contra 115 de la regla; «6.16 pp de ventaja en validación, umbral 5 pp» |
| Razones más frecuentes | x 1434, y 624, 438 x 408 | entre los a llamar del filtro, cuántos tienen cada razón entre sus 3: las 5 atendibles más frecuentes («la llamada puede ofrecer algo») y las 3 de contexto más frecuentes («explican el puntaje, no la llamada»), con barra de 250 px y «n de total». El nombre es la `Frase` con mayúscula inicial | HTML Content | razones (sección 8) | Atendibles: pocas unidades aprobadas en el 1er semestre 124 de 133, pensión no al día 80, pocas evaluaciones en el 1er semestre 14, unidades acreditadas 9, muchas unidades inscritas 9. Contexto: carrera con más riesgo 44, desempleo alto en el año de ingreso 31, modo de ingreso con más riesgo 26 |

**Razones frecuentes.** Se cuentan alumnos, no razones: un alumno suma 1 a cada una de sus 3 variables. El orden es
del más frecuente al menos y, en empate, por el nombre técnico de la variable. Con un solo alumno en el filtro, el
alcance dice «Del único a llamar; tiene 3».

## Página 2. Cómo decide el modelo (D46)

Preguntas: P3 (¿cuántos abandonos encuentro con el 15 %, contra la regla y el azar?), P4 (¿le creo a la
probabilidad?), P5 (¿encuentra igual a cada grupo?) y P6 (¿cuánto depende de las variables de momento ambiguo?). La
página no lleva el chip Carrera (D44).

Titular: «Con {capacidad} llamadas, el modelo halla {hallados del modelo} de {abandonos} abandonos, la regla {hallados
de la regla} y el azar {hallados del azar, 1 decimal}: {K7 de validación} de ventaja en validación y {K7 de prueba} en
la prueba». Con el gold: «Con 133 llamadas, el modelo halla 126 de 284 abandonos, la regla 115 y el azar 42.7: 6.16
pp de ventaja en validación y 3.88 pp en la prueba». Si la lista es de la regla (`MetodoLista` regla, D28): «El modelo
no pasó el umbral de 5 pp sobre la regla: la lista es de la regla simple».

Cuatro paneles de 900 x 426 en 2 columnas de 900 (x 48 y 972) y 2 filas (y 156 y 606):

| Bloque | Posición | Visual | Tecnología | KPI | Referencia |
|---|---|---|---|---|---|
| Captura | x 48, y 156, 900 x 426 | «Si llamo al 15 % de mayor riesgo, ¿cuántos abandonos encuentro?»: % de los 284 abandonos hallados por % de alumnos contactados, de 0 a 100 en los dos ejes; modelo sólido, regla discontinua y azar punteado; la capacidad como línea vertical en `accion` con «133 a llamar (15 %)» y un punto por método. Al costado, los hallados entre los 133 y K7 en las 2 muestras, con sus notas | Deneb para el gráfico, HTML Content para el costado | K1, K2, K7 | Modelo 126 (44.4 %), regla 115 (40.5 %), azar 42.7 (15.0 %). K7: 6.16 pp en validación, «decidió la entrada del modelo: umbral 5 pp»; 3.88 pp en la prueba, «bajo el umbral; no se reaplica: la prueba se abrió una vez, después de decidir» |
| Calibración | x 972, y 156, 900 x 426 | «Cuando el modelo dice 40 %, ¿abandonan 4 de cada 10?»: tasa real contra probabilidad media por decil, con la diagonal punteada; al costado, la tabla de los 10 deciles (alumnos, dice, abandonan) y la nota de 88 u 89 por decil, con K5 | Deneb para el gráfico, HTML Content para la tabla | K5, K6 | Decil 1: 89, dice 1.4 %, abandonan 1.1 %. Decil 7: 88, 34.5 % contra 44.3 %. Decil 8: 88, 59.8 % contra 50.0 %. Decil 10: 88, 98.7 % contra 97.7 %. Brier 0.1078, contra 0.2179 del azar |
| Grupos | x 48, y 606, 900 x 426 | «¿Encuentra igual de bien a los abandonos de cada grupo?»: tabla de los 5 rasgos (D42) en el orden género, nacionalidad, estado civil, edad al ingresar y beca: alumnos, tasa de abandono, hallados «n de m», barra de recall de 150 px con la raya del recall de toda la cohorte, y Brier; «grupo chico» con menos de 30 alumnos (D11). Nota: la capacidad global llega menos a los grupos con poco abandono; internacional no se muestra porque es igual a nacionalidad | HTML Content | K8 | Raya en 44.4 %. Beca sí: 220 alumnos, 7.3 %, 3 de 16, 18.8 %, 0.0578. Edad 19 o menos: 368, 19.0 %, 18 de 70, 25.7 %. Edad 25 o más: 80 de 133, 60.2 %. Nacionalidad otra: 22 alumnos, grupo chico, 2 de 6 |
| Pesos y sensibilidad | x 972, y 606, 900 x 426 | «¿Qué mueve el puntaje?»: las 12 variables de mayor peso de 26 (D35), con barra de 160 px, atendibles en `serieSecundaria` y de contexto en gris, y la marca «ambigua» en las 3 de momento ambiguo (de ellas, entran pensión y beca); al costado, «¿Y sin pensión, deuda y beca?»: K1 y K2 en validación y prueba, con y sin las 3 | HTML Content | P6, K1, K2 de sensibilidad | Unidades aprobadas en el 1er semestre 2.63, unidades inscritas 1.04, pensión al día 0.86 (ambigua), unidades acreditadas 0.78, carrera 0.56; la 12, beca 0.26 (ambigua). PR-AUC de prueba 0.8498 con y 0.7952 sin; recall 15 % de prueba 44.4 % con y 42.3 % sin: halla 120 de los 284 sin ellas, contra 126 |

## Overlays

- **«¿Cómo leer?»**, panel lateral a la derecha (x 1240, y 84, 680 x 996), abierto desde el botón de la cabecera, con
  7 secciones: el corte (cierre del 1er semestre), la capacidad de 133 llamadas, cómo leer una probabilidad, de dónde
  salen las razones (atendibles y de contexto), por qué la lista es la cohorte de prueba, por qué no dice quién
  abandonó, y la notación. Texto sin cifras que dependan del filtro.
- **«Origen y cifras de control»**, ventana central (x 110, y 140, 1700 x 680), abierta desde el pie: datos reales con
  la institución renombrada y el id sintético, la cita de UCI con su licencia, el modelo con el enlace a la model card
  y la semilla 20261213, y la tabla de C1 a C16 con su tipo, su valor, cuántas cifras tiene en Python, cuántas cuadra
  el reporte, la columna DAX y el estado. C1, C10, C11, C12 y C14 dicen dónde se prueban (CI, pruebas de ML o gate de
  datos). La columna DAX dice cuántas cifras de cada C calcula el modelo: C4 2 de 19 y C5 2 de 4. C2, C3, C8 y C9
  dicen «Python y SQL (D49)», porque el modelo no carga los 4,424 alumnos.

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (1,237.6), como se usa en Perú. El prototipo formatea con en-US; en
  R4, las medidas y los specs Deneb fijan los mismos separadores.
- **Decimales:** conteos en enteros; probabilidades, recall y tasas con 1 (D41); K4 con 1 en la tarjeta y en entero en
  el titular («unos 129»); K7 con 2 (6.16 pp); K1 y K5 con 4; pesos con 2; los hallados del azar con 1 (42.7).
- **Redondeo de la probabilidad en texto (D50):** a la mitad hacia arriba sobre sus 4 decimales, en enteros: 0.8865 es
  «88.7 %» y 0.9755 es «97.6 %». El prototipo y el modelo dan el mismo texto en los 885 puestos.
- **Porcentajes y puntos:** con espacio antes de `%` y `pp`. El signo menos es el tipográfico.

## Reglas para R4 y R5

- **`dim_variable` en el gold** (D38): 26 filas desde el catálogo de `ml/desercion` (`Variable`, `Etiqueta`, `Frase`,
  `Atendible`, `Familia`), relacionada con `hecho_razon` y `hecho_peso` por `Variable`. El prototipo la lee con
  `prototipo/consultas/variables.sql`, y `Atendible` coincide con D36 en las 26. `Etiqueta` nombra la variable (pesos y
  tooltips); `Frase` dice el sentido del riesgo y la usan el titular y las razones frecuentes.
- **Frases** (D48), firmadas; en una variable nominal, la categoría del alumno es la de más riesgo:

  | Variable | Frase |
  |---|---|
  | `becario` | sin beca |
  | `calificacion_previa` | estudios previos con más riesgo |
  | `codigo_carrera` | carrera con más riesgo |
  | `desplazado` | desplazado de su lugar de origen |
  | `deudor` | deuda con la institución |
  | `edad_ingreso` | mayor edad al ingresar |
  | `escolaridad_madre` | escolaridad de la madre con más riesgo |
  | `escolaridad_padre` | escolaridad del padre con más riesgo |
  | `evaluaciones_s1` | pocas evaluaciones en el 1er semestre |
  | `modo_postulacion` | modo de ingreso con más riesgo |
  | `necesidades_especiales` | necesidades educativas especiales |
  | `nota_admision` | nota de admisión baja |
  | `nota_calificacion_previa` | nota de estudios previos alta |
  | `nota_s1` | nota media baja en el 1er semestre |
  | `ocupacion_madre` | ocupación de la madre con más riesgo |
  | `ocupacion_padre` | ocupación del padre con más riesgo |
  | `orden_postulacion` | orden de postulación alto |
  | `pension_al_dia` | pensión no al día |
  | `tasa_desempleo` | desempleo alto en el año de ingreso |
  | `tasa_inflacion` | inflación baja en el año de ingreso |
  | `turno_diurno` | turno diurno |
  | `unidades_acreditadas_s1` | unidades acreditadas en el 1er semestre |
  | `unidades_aprobadas_s1` | pocas unidades aprobadas en el 1er semestre |
  | `unidades_inscritas_s1` | muchas unidades inscritas en el 1er semestre |
  | `unidades_sin_evaluacion_s1` | unidades sin evaluación en el 1er semestre |
  | `variacion_pib` | PIB alto en el año de ingreso |
- **Texto de la razón sin unidades inscritas** (D47): R4 escribe «no inscribió unidades en el 1er semestre» en vez de
  «aprobó 0 de 0 unidades del 1er semestre» (25 alumnos, 1 en la capacidad). Cambia solo `Texto` de `hecho_razon`;
  las predicciones y C14 no se mueven.
- **K4 con filtro:** la suma de las probabilidades a 4 decimales de los a llamar del filtro; sin filtro, K4 da 128.8157
  y cuadra con C13.
- **Capacidad global:** `EnCapacidad` viene del gold; el chip filtra filas, nunca recalcula la capacidad.
- **Titular por largo:** la medida arma las variantes y devuelve la primera de 125 caracteres o menos, en el orden de
  la página 1; R5 confirma que esa línea entra en 1824 px.
- **Chip y turno:** el panel elige carrera o turno, no los dos; la página 2 no lleva el chip ni recibe su filtro.
- **Tecnología de cada bloque, confirmada en R5**
  ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)): los gráficos Deneb van en Vega.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` sin filtro, con Enfermería y con el turno nocturno.
