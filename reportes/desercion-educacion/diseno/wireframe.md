# Wireframe del reporte: alumnos en riesgo del Instituto Politécnico Brezania

Estado: **firmado por Jurgen** (2026-12-21, mejoras de impacto). Reemplaza al wireframe firmado el 2026-12-14 (R3b).
Cada página responde preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las
cifras de referencia son las del [prototipo](prototipo.html) sin filtros; el prototipo las lee del gold con
`herramientas/extraer_prototipo.py` y las cuadra sin tolerancia con los 2 manifiestos: el del generador
(`generadores/educacion/manifiesto.json`) y el del modelo (`ml/desercion/manifiesto.json`). Cuadran 226 de 226 cifras.
Las decisiones de este diseño son D58 a D62 de la spec; las anteriores siguen vigentes donde estas no las reemplazan.
Los puntos, las fotos, los temas y la lista conservan el diseño de R3b.

El diseño vive en `estilo.json` y [chrome/](chrome/); los tokens, el tema y `vega-config.json` son sus derivados.

## Dirección de arte

| Capa | Valor | Archivo |
|---|---|---|
| Marca | Brezania: cian `accion` #61D0E5, tinta #E9F0F2, lienzo #0D1416 | `estilo.json` |
| Modo | oscuro | ídem |
| Superficie | plana: sin tarjetas, bordes ni sombras; separan el aire y una línea de 1 px en `borde` | ídem |
| Radio | recto, 0 px | ídem |
| Riel | compacto, 88 px, con ícono y nombre por página ([ADR 0027](../../../docs/adr/0027-superficie-plana-y-riel-compacto.md)) | `chrome/spec.json` |

## Lienzo y chrome comunes

Plantilla `operativo` de layout-toolkit, 1920x1080. El chrome sale de [chrome/spec.json](chrome/spec.json) y es igual en
las 2 páginas, salvo la página activa y la fila de filtros. Las posiciones exactas están en
[zonas.json](chrome/salida/zonas.json).

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Riel | x 0 a 88 | monograma «B», «Brezania» y las páginas «Lista» (y 128) y «Modelo» (y 206), 72 x 62 desde x 8; la activa, en un bloque `accion` con una barra de tinta contra el borde | todo | un botón transparente sobre cada página |
| Nombres | x 136, y 24 | nombre de la página («Lista de acción», «Desempeño del modelo») y, debajo, «Alumnos en riesgo de Brezania», con filete en x 435.8 | todo | nada |
| Titular | x 459.8, y 21, 1081.4 x 40 | titular de hallazgo, en una línea de 22 px y 90 caracteres como máximo | nada | el titular, desde una medida |
| Filtro Carrera | x 194.8, y 80, 320 x 30; solo en la página 1 | lista desplegable de 15 nombres, con «Todas»; el más largo se lee entero | la etiqueta y la línea bajo el valor | el slicer |
| Filtro Turno | x 596.8, y 80, 120 x 30; solo en la página 1 | lista desplegable: «Todas», diurno y nocturno | la etiqueta y la línea bajo el valor | el slicer |
| Corte | y 80, 560 x 32: x 748.8 en la página 1 y x 136 en la 2 | la línea de contexto de la página. Es el único lugar del corte | nada | el texto, desde una medida |
| «Restablecer filtros» | x 1589.2, y 24, 148 x 44; solo en la página 1 | ícono y texto | nada | el botón, con un marcador sin filtros ni selecciones que declara ocultos los visuales de la ayuda ([ADR 0025](../../../docs/adr/0025-lo-que-filtra-va-en-deneb.md)) |
| «¿Cómo leer?» | x 1761.2, y 24, 110.8 x 44 | ícono y texto | nada | el botón, que abre la ayuda |
| Contenido | x 136, y 128, 1736 x 904 | los visuales; la página 1 empieza en y 124 | nada | todo |
| Pie | y 1064 | «Página N de 2» al centro e «Información al cierre del 1er semestre» a la derecha | los dos | nada |

La navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)). No hay
«Origen y cifras de control» ni la fuente en el pie (D61): la cita de UCI y los créditos van al final de «¿Cómo
leer?», y el origen completo, en la spec y en el README.

## Qué filtra a qué

| Al hacer clic en | Cambia | No cambia |
|---|---|---|
| Foto de una carrera | titular, puntos, temas y lista, y suelta el tema elegido. Otro clic en la misma foto la limpia | página 2 |
| Foto de todas las carreras | todo vuelve al inicio, igual que «Restablecer filtros» | |
| Filtro Carrera o Turno | titular, puntos, temas, lista y fotos: quedan la de todas y la elegida, o las 4 primeras del turno | el tema elegido, página 2 |
| Un tema | puntos y lista, y suelta la foto elegida. Otro clic limpia | cifras de carreras y de temas, la carrera del filtro, página 2. El titular, si no había una foto elegida |
| «Restablecer filtros» | todo vuelve al inicio | |

La foto y el tema no se suman (D57): Power BI guarda la selección de un solo visual a la vez, así que elegir uno suelta
el otro. Para ver un tema dentro de una carrera, la carrera se elige en el filtro Carrera, que convive con el tema. La
ayuda de «Temas de la llamada» lo dice, y dice también que con Ctrl el clic en un tema conserva la foto (verificado en
el servicio).

Los 2 filtros y las fotos van sobre `Carrera[Carrera]` y `Carrera[Turno]`: Gestión y Servicio Social, con un código por
turno, son una sola fila y el filtro Turno las separa.

## Reglas comunes

- **Capacidad global** (D9): 133 llamadas, el 15 % de los 885. Elegir una carrera muestra cuántas de las 133 le tocan;
  no las reparte de nuevo.
- **Color.** `principal` (cian) es para los alumnos a llamar y para el modelo; `tintaSuave` y `contexto`, para el resto;
  `tinta`, para lo elegido (marco de la foto, línea del tema, página activa). Sin rojo ni verde para un alumno. En la
  curva, modelo en línea sólida, regla en discontinua y azar en punteada. Todo sale de [tokens.json](tokens.json).
- **Riesgo** (D41): con 1 decimal; «más de 99.9 %» si redondea a 100 y «menos de 0.1 %» si redondea a 0 (hoy no hay
  ninguno).
- **Sin resultado real en la página 1** (D12). La página 2 usa `Abandona` solo en agregados.
- **Títulos** (D60): cada bloque nombra lo que muestra; la conclusión va en el subtítulo.
- **Redacción.** Unas 60 palabras de prosa por página. «Cohorte», «pp», «recall», «Brier», «PR-AUC» y «decil» no salen
  en las páginas.

## Página 1. Lista de acción

Preguntas: P1 (¿a qué alumnos llamo primero?) y P2 (¿por qué está en riesgo cada uno?).

**Titular** (D51): cuántos llamar y la razón más común de las que se pueden conversar (`Atendible`) entre los a llamar
del filtro, como frase. Sin filtro, «N alumnos por llamar esta semana»; con filtro, «N alumnos {alcance} por llamar»,
con «de {carrera}», «de {carrera}, del turno {turno}» o «del turno {turno}». La razón se suma como «, y M de ellos
{frase}»; si la tienen todos, «, y todos {frase}»; si es una falta y la tienen todos, «, y ninguno {frase sin «no»}»;
con 1 alumno, «, y {frase}». Si pasa de 90 caracteres, va la forma breve («, M con pocas unidades aprobadas») y, si
tampoco entra, solo el sujeto. Sin nadie a llamar: «Ningún alumno {alcance} por llamar esta semana».

Ejemplos con el gold (largo entre paréntesis):

- Sin filtro: «133 alumnos por llamar esta semana, y 124 de ellos aprobaron pocas unidades» (75).
- Gestión: «25 alumnos de Gestión por llamar, y 24 de ellos aprobaron pocas unidades» (72).
- Enfermería: «13 alumnos de Enfermería por llamar, y todos aprobaron pocas unidades» (69).
- Agronomía: «7 alumnos de Agronomía por llamar, y ninguno tiene la pensión al día» (68).
- Turno nocturno: «24 alumnos del turno nocturno por llamar, y 22 de ellos aprobaron pocas unidades» (80).
- Biocombustibles: «1 alumno de Tecnologías de Producción de Biocombustibles por llamar, sin la pensión al día» (90, el
  más largo).
- Gestión de Publicidad y Marketing, sin la razón: «8 alumnos de Gestión de Publicidad y Marketing por llamar» (57).

**Contexto:** «Corte al cierre del 1er semestre. Riesgo de abandono estimado por el modelo.»

| Bloque | Posición | Visual | Tecnología | KPI | Referencia, sin filtro |
|---|---|---|---|---|---|
| Alumnos por riesgo | x 136, y 124, 1736 x 208 | los 885 en orden de riesgo, 8 por columna, de izquierda a derecha: paso de 15.66 px y radio de 5.5. Los 133 a llamar en `principal`; el resto en `tintaSuave`, más tenue a menor riesgo. Una línea vertical separa a los que se llaman. Debajo, el riesgo del primero, del último a llamar y los pasos por 50, 25, 10 y 3 %. Al filtrar, los que no entran bajan a 13 % de opacidad **sin moverse**. Tooltip: puesto, id, carrera y riesgo | Deneb | K4, capacidad (C6) | «133 por llamar esta semana»; «752 quedan para después»; más de 99.9 %, 89.8 % |
| Llamadas por carrera | x 136, y 356, 344 x 552 | «Todas las carreras» y las 4 con más alumnos a llamar, con foto, la parte que representan y la cifra; un botón sobre la de todas | Deneb, emite | capacidad | Todas 133, 15.0 % de 885. Gestión 25 de 123, Servicio Social 14 de 120, Enfermería 13 de 160, Educación Básica 12 de 41 |
| Nota de las otras carreras | x 136, y 908, 344 x 124 | «Las otras 11 suman 69 y están en el filtro Carrera.»; vacía con una carrera elegida | HTML Content | | |
| Temas de la llamada | x 536, y 356, 304 x 436 | los a llamar en 3 temas sin cruce (D53), con un punto por alumno, 24 por fila | Deneb, emite | razones (spec, sección 8) | Estudios y pagos 76, solo estudios 52, solo pagos 5 |
| Qué se espera de la lista | x 536, y 792, 304 x 240 | «De los 133, el modelo espera que abandonen 129.» y «Con 133 llamadas, la lista encuentra 126 abandonos, 11 más que una regla simple.» Con 1 alumno, la primera dice su riesgo; la segunda no cambia con el filtro | HTML Content | K4, K2 | 129 (C13: 128.8157); 126 contra 115 |
| Lista de llamadas | x 896, y 356, 976 x 676 (cabeza fija de 60 px) | puesto, id, carrera (con el turno si es nocturno), riesgo, qué conversar y contexto, en orden de riesgo y con desplazamiento. «Qué conversar» junta las razones atendibles; «Contexto, no se atiende», las demás (D36). Después del último a llamar, «Hasta aquí, las llamadas de esta semana». El subtítulo dice qué alumnos trae | HTML Content | razones | Puesto 1: A0475, Turismo, más de 99.9 %, «Aprobó 0 de 5 unidades. Pensión no al día». Puesto 133: A2405, Enfermería, 89.8 % |

## Página 2. Desempeño del modelo

Preguntas: P3 a P6. La página no lleva filtros ni recibe los de la página 1 (D44) y no tiene «Restablecer filtros».

**Titular** (D58): «De los {abandonos} abandonos, la lista encuentra {hallados}, pero solo {hallados del grupo} de los
{abandonos del grupo} {grupo}». Con el gold: «De los 284 abandonos, la lista encuentra 126, pero solo 18 de los 70 de 19
años o menos» (87). Si la lista es de la regla (D28): «El modelo no superó a la regla simple por 5 puntos y la lista
usa la regla».

**Grupo en foco** (D59): al que más abandonos le faltan para encontrarse al ritmo del total, entre los de 30 alumnos o
más (D11). Va en color; el subtítulo dice su porcentaje contra el del total y, al pie, su acción: «Dar un seguimiento
aparte a este grupo.» Con el gold: 19 años o menos, 13 abandonos; 20 a 24, 8; becarios, 4.

**Contexto:** «Corte al cierre del 1er semestre. Medido con 885 alumnos que el modelo nunca vio.»

| Bloque | Posición | Visual | Tecnología | KPI | Referencia |
|---|---|---|---|---|---|
| Abandonos encontrados por método | x 136, y 128, 880 x 290 | una franja de 284 puntos por método, 5 por columna, con los encontrados encendidos; la cifra y el porcentaje. El subtítulo dice cuántos más que la regla | Deneb | K2 | Modelo 126 (44.4 %), regla 115 (40.5 %), azar 42.7 (15.0 %) |
| Ventaja sobre la regla | x 136, y 426, 880 x 30 | «Al elegirlo superó a la regla por N puntos y se pedían 5. En la prueba final, por M.» | HTML Content | K7 | 6.2 al elegirlo y 3.9 en la prueba final |
| Abandonos encontrados según llamadas | x 1080, y 128, 792 x 328 | abandonos encontrados por alumnos llamados, de 0 a 885, con los 3 métodos; la raya marca las 133 llamadas de la semana | Deneb | K2 | La misma captura de C12: al llamar a los 885, los 3 encuentran 284 |
| Riesgo estimado vs abandono real | x 136, y 496, 464 x 536 | un punto por cada uno de los 10 grupos, con la diagonal punteada; subtítulo «Se cumple mejor en los extremos.» | Deneb | K6 | Grupo 7: estima 34.5 %, abandonan 44.3 %. Grupo 8: 59.8 % contra 50.0 % |
| Abandonos encontrados por grupo | x 664, y 496, 560 x 536 | 5 rasgos (D42) y 11 grupos, un punto sobre una línea de 0 a 100 %, con la raya del total, el porcentaje y «n de m»; «muy pocos» con menos de 30 alumnos (D11) | HTML Content | K8 | Raya en 44.4 %. Beca sí: 18.8 %, 3 de 16. 19 o menos: 25.7 %, 18 de 70. 25 o más: 60.2 %, 80 de 133 |
| Datos con más peso en el puntaje | x 1288, y 496, 584 x 536 | los 12 pesos mayores (D35), un punto sobre una línea: en `principal` los que se pueden conversar y en `contexto` los demás; con asterisco, los de fecha dudosa. Subtítulo «Primero, las unidades aprobadas.» y nota «* Sin pensión, deuda ni beca, el modelo encuentra 120 abandonos.» | HTML Content | P6, K2 de sensibilidad | Unidades aprobadas 2.6, inscritas 1.0, pensión al día 0.9, acreditadas 0.8, carrera 0.6; la 12, beca 0.3 |

## Overlays

Solo **«¿Cómo leer?»** (D55): marcadores numerados sobre cada bloque y un panel a la derecha (x 1480, y 0, 440 x 1080)
con la misma numeración y «Cerrar». El velo también cierra. Sin cifras que dependan del filtro. Los textos salen de
`prototipo/overlays.js`; las citas y los créditos van como texto, porque el HTML Content no abre enlaces en el servicio.

| Página | Entradas numeradas | Cierre sin número | Al final |
|---|---|---|---|
| 1 | Alumnos por riesgo, Llamadas por carrera, Temas de la llamada, Lista de llamadas | Resultado real | créditos de las fotos y la cita de UCI |
| 2 | Abandonos encontrados por método, Abandonos encontrados según llamadas, Riesgo estimado vs abandono real, Abandonos encontrados por grupo, Datos con más peso en el puntaje | Alumnos de la medición | la cita de UCI |

## Fotos

De `docs/rediseno-visual/fotos/elegidas/`, recortadas con `herramientas/fotos.py` ([fotos.json](fotos/fotos.json),
créditos en [fotos/CREDITOS.md](fotos/CREDITOS.md)): todas, las 4 carreras con más llamadas y «otras carreras».

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (1,237), como se usa en Perú. El prototipo formatea con en-US y las
  medidas y los specs Deneb fijan los mismos separadores.
- **Decimales** (D62): uno como máximo bajo 100 y ninguno desde 100, con el corte medido después de redondear. Vale
  también para los pesos, la ventaja sobre la regla y las notas y el PIB dentro de una razón. Los conteos van enteros;
  las probabilidades, con 1 decimal (D41).
- **Redondeo de la probabilidad en texto (D50):** a la mitad hacia arriba sobre sus 4 decimales, en enteros: 0.8865 es
  «88.7 %» y 0.9755 es «97.6 %». El prototipo y el modelo dan el mismo texto en los 885 puestos. Lo mismo vale para el
  recall, la tasa de abandono y la probabilidad media, que llegan con 4 decimales (`porcentajeDato` de `comun.js`).
- **Porcentajes y puntos:** con espacio antes de `%`. El signo menos es el tipográfico.

## Verificación

- **Prototipo** (2026-12-22): `docs/rediseno-visual/verificar_v4.py` (cuartel), 63 estados contra un cálculo propio del
  gold, sin tolerancia: cada carrera por foto y por filtro, cada turno, cada tema y sus cruces, y la página 2.
  Comprueba además que los datos sostengan las frases fijas.
- **PBIP contra el prototipo** (2026-12-22): textos y geometría iguales en 50 casos de la página 1 y 2 de la página 2;
  cuadre del modelo de 9,746 cifras.
- **Contraste AA:** los pares de `tokens.json`, en [qa/contraste.md](../qa/contraste.md).

## Reglas de construcción

- **`dim_variable` en el gold** (D38): 26 filas desde el catálogo de `ml/desercion` (`Variable`, `Etiqueta`, `Frase`,
  `Atendible`, `Familia`), relacionada con `hecho_razon` y `hecho_peso` por `Variable`. El prototipo la lee con
  `prototipo/consultas/variables.sql`, y `Atendible` coincide con D36 en las 26. `Etiqueta` nombra la variable (pesos y
  tooltips); `Frase` dice el sentido del riesgo y la usa el titular. `Familia` da el tema de la llamada (D53).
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

- **Texto de la razón sin unidades inscritas** (D47): `hecho_razon` escribe «no inscribió unidades en el 1er semestre»
  en vez de «aprobó 0 de 0 unidades del 1er semestre» (25 alumnos, 1 en la capacidad).
- **K4 con filtro:** la suma de las probabilidades a 4 decimales de los a llamar del filtro; sin filtro, K4 da 128.8157
  y cuadra con C13.
- **Capacidad global:** `EnCapacidad` viene del gold; los filtros recortan filas, nunca recalculan la capacidad.
- **Tema en su propia tabla** (D53): 3 temas y una cuarta fila para quien no tiene ninguno, relacionada con `Alumno`.
  Si el tema fuera una columna de `Alumno`, al filtrar se irían filas del visual de puntos.
- **Los puntos no se mueven:** el visual agrupa por `Alumno[IdAlumno]` y su puesto se calcula sin los filtros de
  `Carrera` y del tema; otra medida dice si el alumno entra en lo elegido. Medido en Desktop con Gestión: 885 filas.
- **Titular por largo:** la medida devuelve la primera variante de 90 caracteres o menos.
- **Grupo en foco:** `Grupo Faltantes` da los abandonos que le faltan a cada grupo sin los chicos; el mayor lo leen el
  titular, la fila en color, el subtítulo y la acción.
- **Tecnología** ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)): los gráficos Deneb
  van en Vega.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` sin filtro, con cada carrera, con cada turno y con sus cruces.
