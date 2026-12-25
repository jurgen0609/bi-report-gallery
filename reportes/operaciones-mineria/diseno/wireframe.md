# Wireframe del reporte: carguío y acarreo de Minera Cuprandes

Estado: **firmado por Jurgen** (2026-12-08, R3 de V2 Operaciones). Cada página responde preguntas de la sección 4 de
la [spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las cifras de referencia son las del
[prototipo](prototipo.html), que las lee del gold con `herramientas/extraer_prototipo.py` y las cuadra sin
tolerancia con el manifiesto del generador (28 de 28 cifras de control que muestra). Lo que la firma cambió de la
spec está en su enmienda 3 (sección 17).

El rediseño con la marca de Cuprandes está al final, en «Rediseño R8», **firmado por Jurgen el 2026-12-24**. Hasta la
reconstrucción, el reporte publicado sigue las secciones de abajo.

## Lienzo y chrome comunes

Plantilla `operativo` de layout-toolkit 1.6.0, modo oscuro, 1920x1080 con grilla de 12 px. El chrome sale de
[chrome/spec.json](chrome/spec.json) con el tema del nivel y la marca del reporte
([chrome/marca/](chrome/marca/)). Es igual en las 2 páginas, salvo la pestaña activa:

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Cabecera | y 0 a 84 | monograma, título, subtítulo, pestañas, «¿Cómo leer?», turno y hora de corte | monograma, título, subtítulo y pestañas con la activa marcada | botones sobre las pestañas, botón de ayuda, y turno y hora de corte con el botón que abre su selector |
| Titular | y 96, alto 36, ancho completo | titular de hallazgo de la página | nada | el titular, desde una medida |
| Contenido | y 156 a 1032 | los visuales, sobre la grilla de [zonas.json](chrome/salida/zonas.json) | nada | todo |
| Pie | y 1044 a 1080 | fuente, página n de 2, «Origen y cifras de control», turno y corte | fuente y número de página | el enlace al overlay, el turno y el corte |

La cabecera, de izquierda a derecha:

- **Monograma**: círculo de radio 22 centrado en (70, 44), con la «C» de Minera Cuprandes en el color de la cabecera
  sobre el texto claro. Sale de `diseno/tactico/chrome/marca/generar_marca.ps1 -Letra C`.
- **Título y subtítulo** en x 108: «Carguío y acarreo», 28 px semibold con línea base 42, y «Minera Cuprandes, Tajo
  Norte. Toneladas métricas secas», 14 px con línea base 66. Son los del reporte, iguales en las 2 páginas.
- **Pestañas** desde x 518.5, 48 px después del subtítulo: «Turno en curso» (141.5 px) y «Equipos por desvío»
  (171.8 px), con el área de clic en y 18 y 40 de alto. Texto de 16 px semibold con línea base 42; la activa va en el
  texto claro con una marca de 3 px en el color de acción en y 52, y la otra en el texto suave.
- **«¿Cómo leer?»** en x 1353.2, y 24, 134.8 x 36.
- **Turno y hora de corte** en el hueco de x 1512, y 10, 360 x 64: «Turno» con el turno elegido y «Corte» con la hora
  en 44 px y una flecha ▾. Todo el hueco abre el panel del selector (x 1512, y 84, 360 x 612): un segmentador
  jerárquico «Turno ▸ hora» en lista, con el turno más reciente arriba, que se cierra con ✕ o con un clic fuera.

Reglas comunes:

- **Navegación propia.** La navegación de páginas de Power BI va apagada: se navega con un botón transparente sobre
  cada pestaña, en el área de `zonas.json[].navegacion`. La pestaña activa ya viene marcada en el SVG de su página.
- **Turno y hora de corte** (un solo selector en panel, por defecto 30/09 A a las 14:00): todo lo que pasa después del
  corte queda fuera de cada cifra. Es el único control del reporte.
- **Gris para lo que va en plan.** Ámbar y rojo solo en lo que pide acción, siempre con forma: cuadrado para
  prioridad 1, círculo para prioridad 2 y triángulo para prioridad 3. En una tarjeta, el ámbar marca un desvío bajo
  el plan o un ritmo que pide más que la mejor hora.
- **Titulares de hallazgo**: una medida por página arma la frase con sus cifras (plantillas abajo).
- **Lectura a 4 m en la página 1**: cifras de 88 px y frases de 24 a 30 px.
- **Datos sintéticos**: lo dicen el pie de cada página y el overlay de origen.

## Página 1. Turno en curso (dirección O2, muro de sala)

Preguntas: P1 (¿vamos al ritmo del plan del turno?), P2 (qué equipo está detenido o lento), P3 (dónde hay cola) y
P4 (a qué ritmo hay que ir).

Titular, según el corte:

- Bajo el plan: «{desvío} t bajo el plan a las {hora}; hace falta ir a {ritmo} t/h para cerrar en plan». A las 14:00:
  «2,350 t bajo el plan a las 14:00; hace falta ir a 6,870 t/h para cerrar en plan». Responde la pregunta principal
  sin un clic (prueba de los 5 segundos).
- Sobre el plan: «{desvío} t sobre el plan a las {hora}; basta con {ritmo} t/h para cerrar en plan». A las 17:00:
  «969 t sobre el plan a las 17:00; basta con 5,316 t/h para cerrar en plan».
- Turno cerrado: «El turno cerró con {real} t: {desvío} t {sobre o bajo} el plan ({desvío %})». A las 19:00: «El
  turno cerró con 83,328 t: 6,528 t sobre el plan (+8.5 %)».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia a las 14:00 |
|---|---|---|---|---|---|
| Toneladas al corte | x 48, y 156, 592 x 232 | cifra de 88 px con su unidad, desvío en t y %, y el plan al corte; borde y desvío en ámbar bajo el plan | HTML Content | K1, K2, K3 | 42,450 t; −2,350 t, −5.2 %; plan al corte 44,800 t |
| Ritmo para cerrar en plan | x 664, mismo tamaño | t/h que faltan contra la mejor hora cerrada hasta el corte, en ámbar si pide más que ella; con el turno cerrado, «Mejor hora del turno» | HTML Content | K4 | 6,870 t/h; la mejor hora fue 8,946 t, de 11:00 a 12:00; faltan 34,350 t en 5 h |
| Camiones produciendo | x 1280, mismo tamaño | camiones en Tiempo Productivo de los 24, con el desglose por causa en nombres cortos (hasta 32 caracteres en la línea, el resto en la nota); sin color | HTML Content | K5 | 15 de 24; 7 en cola, 1 detenido; 1 en mantenimiento |
| Barra del turno | x 48, y 412, 1824 x 132 | escala de toneladas hasta el mayor entre el plan del turno y el real: real acumulado en gris, marca del plan al corte, y plan del turno al final o como marca si el real lo pasa | HTML Content | K1, K2 | 42,450 t real; plan al corte 44,800 t; plan del turno 76,800 t a las 19:00 |
| Qué hacer ahora | x 48, y 568, 1824 x 464 | lista por prioridad, en filas de 68 px: marca con forma, equipo, qué pasa y qué hacer; con la leyenda de prioridad arriba | HTML Content | lista de acción (C10) | C-14, A1, detenido hace 48 min; P-03, A2, 7 camiones y 21.4 min; C-07, A3, 30.0 %; P-04, A4, faltan 30 min |

La barra no lleva el eje de horas del canvas O2: el plan horario no es parejo (5,200 t de 07:00 a 08:00, 5,600 t de
12:00 a 13:00, 4,800 t en la última hora), así que una hora y una tonelada no caen en el mismo punto.

La lista tiene lugar para 5 filas. En el período, un corte llega a 4 acciones (45 de los 324 cortes tienen alguna).
Sin acciones dice: «Ningún equipo cumple una regla de acción a las {hora}. Las reglas están en «¿Cómo leer?».». En el
turno de referencia pasa a las 08:00, 09:00, 10:00, 11:00 y 13:00.

## Página 2. Equipos por desvío (dirección O3, lista de acción primero)

Preguntas: P2, P3 y P5 (qué disponibilidad, uso y eficiencia deja el turno).

Titular: «{n} equipos piden acción a las {hora}; el mayor desvío es de {equipo}, {t} t bajo su plan al corte». Con un
equipo, «1 equipo pide»; sin acciones, «Ningún equipo pide acción a las {hora}; …»; si todos van sobre su plan, la
segunda parte dice «todos van sobre su plan al corte; el más justo es {equipo}». A las 14:00: «4 equipos piden acción
a las 14:00; el mayor desvío es de P-03, 1,435 t bajo su plan al corte». A las 13:00: «Ningún equipo pide acción a las
13:00; el mayor desvío es de P-03, 1,714 t bajo su plan al corte».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia a las 14:00 |
|---|---|---|---|---|---|
| Toneladas al corte | x 48, y 156, 438 x 96 | cifra compacta, con el desvío en t y en % del plan al corte | HTML Content | K1, K2, K3 | 42,450 t; −2,350 t; −5.2 % del plan al corte |
| Disponibilidad física | x 510, mismo tamaño | en gris, sin delta, con los otros turnos de la misma letra al mismo corte | HTML Content | K6 | 95.8 %; 87.9 % en los otros turnos A al corte |
| Uso de la disponibilidad | x 972, mismo tamaño | igual, con la eficiencia debajo | HTML Content | K7, K8 | 92.9 %; 87.5 % en los otros A; eficiencia 80.8 % |
| Espera en cola | x 1434, mismo tamaño | la espera más larga al corte con su lugar, en ámbar si A2 se cumple; la media por ciclo de la última hora debajo; «Sin cola» si no hay camiones en cola | HTML Content | K9 | 21.4 min, Frente P-03; media de la última hora 1.7 min (28 ciclos) |
| Equipos | x 48, y 276, 1208 x 756 | tabla de 28 filas de 24 px, ordenada por desvío y con C-19 al final: marca y regla, equipo, estado al corte, dónde, desde, t al corte, desvío, barra contra su plan al corte (ámbar o rojo solo en las filas con acción), ciclo medio y línea de t por hora; nota y leyenda al pie | HTML Content | K10, desvío por equipo, lista de acción | P-03 −1,435; P-04 −979; C-14 −341; P-01 +210; 23 equipos bajo su plan y 4 sobre él; C-19 «sin plan, en taller» |
| Toneladas por hora | x 1280, y 276, 592 x 340 | las 12 horas: barras grises del real hasta el corte y la marca del plan de cada hora, con el rótulo en la última hora cerrada | Deneb | K1 y K2 por hora | de 13:00 a 14:00, 8,341 t contra 6,800 de plan |
| Eventos del turno | x 1280, y 640, 592 x 392 | inicio, voladura, detenciones, cambios de frente, mantenimientos y limpiezas que empiezan antes del corte, con su hora; cerrado, con su duración; programado, hasta su fin previsto; sin cerrar, en curso | HTML Content | eventos de `hecho_estado` | 07:00 inicio del turno A; 07:00 C-19 en mantenimiento hasta las 19:00; 09:40 voladura, 27 equipos, 40 min; 13:12 C-14 detenido, en curso hace 48 min; 13:30 P-04 cambio de frente hasta las 14:30; 13:35 P-03 limpieza de frente, 20 min |

Las colas no van en los eventos: se ven en la regla A2, en la espera y en la tabla. Palas y camiones comparten la
escala de la barra de desvío, así que la de un camión es corta: la cifra de al lado manda. El plan al corte de un
camión es el de la mina entre los camiones programados, y no se suma entre camiones.

## Overlays

- **«¿Cómo leer?»**, panel lateral de 620 px a la derecha (x 1300, y 84, alto 996), abierto desde el botón de la
  cabecera: la hora de corte, cómo se cuenta una tonelada, el ritmo, la prioridad con las 4 reglas y sus umbrales,
  disponibilidad, uso y eficiencia según GMG, la espera y el ciclo, y las tres lecturas de abajo. Sin cifras del
  turno: no se desactualiza al cambiar el corte.
- **«Origen y cifras de control»**, ventana central de 1700 x 740 (x 110, y 130), abierta desde el pie: de dónde salen
  los datos, el guion del turno de referencia, el modelo de tiempos de GMG con su cita, y las cifras de control con su
  valor en Python (manifiesto), SQL (dbt) y DAX en vivo (el de este reporte, sin la selección del corte), y su estado.

## Lecturas que el reporte explica

Tres cifras parecen errores y no lo son. «¿Cómo leer?» lo dice, sin cifras, en «Tres lecturas que no son errores»:

1. **La última hora va muy sobre su plan.** El plan de la última hora es bajo (4,800 t) por el cambio de turno, pero
   la simulación no frena: el turno de referencia saca 9,126 t en esa hora y cierra 8.5 % sobre el plan.
2. **A las 18:00, A4 marca a C-19.** Su mantenimiento programado termina a las 19:00, con el turno, y A4 avisa de todo
   evento programado que termina en 60 min o menos.
3. **A las 08:00 la mejor hora es la única cerrada**, y casi todos los camiones llevan 0 t: su primera descarga cae
   después de la primera hora.

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (42,450), como se usa en Perú. Las medidas usan la locale `es-PE` y
  los specs Deneb declaran los mismos separadores.
- **Toneladas completas**, en enteros y con su unidad: 42,450 t y 6,870 t/h. Ninguna cifra de las páginas llega a
  millones, y en la sala se leen completas: no se abrevian con K.
- **Porcentajes** con 1 decimal y espacio antes de `%`. **Minutos** con 1 decimal, salvo los enteros (48 min).
  **Horas** en 24 h (13:12).
- **Signos:** el desvío lleva siempre su signo, con el menos tipográfico (−2,350) y el más explícito (+210).

## Reglas para R4 y R5

- **Navegación nativa apagada.** La página 2 va con `visibility: HiddenInViewMode`: con una sola página visible,
  Power BI no dibuja pestañas. Las 2 pestañas navegan con botones de acción «Navegación de página» (R5, ADR 0015).
- **Selector de la cabecera**, un solo segmentador jerárquico en panel sobre la tabla `Corte` desconectada
  ([ADR 0013](../../../docs/adr/0013-turno-y-corte-desconectados.md)): los 27 turnos (por defecto 30/09 A) y las 12
  horas de cada uno (de 08:00 a 19:00 en el A y de 20:00 a 07:00 en el B; por defecto 14:00), sin `general.filter` y
  con el estado inicial desde las medidas ([ADR 0015](../../../docs/adr/0015-selector-en-panel-y-navegacion-propia.md)).
  El prototipo solo cubre el turno de referencia.
- **Tecnología de cada bloque, confirmada en R5**
  ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)): los gráficos Deneb van en Vega.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` en las 12 horas de corte del turno de referencia, y los de dbt en los otros 26 turnos.
- **El tooltip de detalle de equipo** que dejaba abierto la sección 13 de la spec no entra: la tabla de la página 2
  ya da estado, lugar, ciclo y la línea de toneladas por hora de cada equipo.

## Rediseño R8 (firmado por Jurgen el 2026-12-24)

Mismos datos, medidas, reglas de aviso y umbrales. Cambian la marca, la composición y los textos. El prototipo es
[prototipo.html](prototipo.html) y su marco (tokens y chrome) está en [propuesta/](propuesta/). Lo lee el supervisor de
turno en la sala de control, a unos 4 m: en la página 1 las cifras principales miden 80 px y ninguna frase baja de 20 px.

**Marco común.** Riel de íconos de 88 px, nombre de página y de reporte, filete, titular, «Restablecer filtros» y «¿Cómo
leer?». Debajo, Turno, Corte y la línea de contexto «Toneladas métricas secas vs plan al corte». El pie lleva la página y
la fecha de la información. Superficie plana, en oscuro, con el cobre como único acento. El ámbar y el rojo quedan para los
avisos, siempre con su forma.

**Vocabulario.** El reporte se llama «Producción de mina, Cuprandes», y el estado «Acarreo» se muestra como «Viaje
cargado». El dato de origen conserva su nombre: solo cambia el texto en pantalla.

### Página 1. Turno en curso

| Bloque | Posición | Qué muestra | A las 14:00 |
|---|---|---|---|
| Toneladas al corte | bloque protagonista, x 136, y 128, 1736 x 200 | toneladas y desvío en % | 42,450 t; −5.2 % |
| Avance vs plan | mismo bloque, al centro | real, tramo que falta o sobra con su corchete, plan al corte y plan del turno | −2,350 t; 44,800; 76,800 |
| Ritmo requerido | mismo bloque, a la derecha | t/h que faltan, mejor hora y lo que falta; con el turno cerrado, «Mejor hora» | 6,870 t/h |
| Variación por pala vs plan | x 136, y 344, 1736 x 356 | cascada horizontal del plan al real, una fila por pala, con su estado, sus toneladas y un ícono por camión en su frente | P-03 −1,435; P-04 −979; P-02 −146; P-01 +210 |
| Avisos por prioridad | x 136, y 716, 1128 x 316 | acción, motivo y toneladas del equipo; sin avisos, lo dice y nombra la pala que más pierde | C-14, P-03, C-07 y P-04 |
| Camiones produciendo | x 1280, y 716, 592 x 316 | cifra, un ícono por camión y el desglose de los que no producen | 15 de 24 |

Titular, según el caso (90 caracteres como máximo; el más largo de los 324 cortes mide 68):

| Caso | Texto |
|---|---|
| Bajo el plan | Faltan 2,350 t para ir en plan, y 1,435 son de P-03 |
| Una pala pierde más que el total | P-04 va 2,679 t bajo su plan y las demás palas recuperan 762 |
| Sobre el plan, con una pala atrás | El turno va 969 t sobre el plan, aunque a P-04 le faltan 2,210 |
| Sobre el plan, sin palas atrás | El turno va {t} t sobre el plan y ninguna pala está atrasada |
| Cerrado | El turno cerró 6,528 t sobre el plan, aunque P-04 quedó 1,445 abajo |

El caso cerrado bajo el plan y el cerrado con las 4 palas en plan tienen su propia frase en `prototipo/turno.js`. Si dos
palas pierden lo mismo, va la de código menor.

### Página 2. Desvío por equipo

| Bloque | Posición | Qué muestra |
|---|---|---|
| Cuatro cifras | y 128, 422 x 104 cada una | toneladas, disponibilidad física, uso de la disponibilidad y espera más larga en cola |
| Desvío por equipo vs plan | x 136, y 248, 1112 x 784 | los 28 equipos, del más atrasado al más adelantado; la marca de prioridad reemplaza al código de la regla |
| Toneladas por hora y eventos | x 1264, y 248, 608 x 784 | un trazo del plan al real por hora y, sobre el mismo eje, una fila por causa ([ADR 0030](../../../docs/adr/0030-horas-y-eventos-en-un-eje.md)) |

Titular: «20 de 23 camiones van bajo su plan y el más atrasado es C-14, con 341 t». Tiene variantes para todos, uno o
ninguno bajo su plan.

### Lo que sale

- El overlay «Origen y cifras de control»: el origen y el cuadre quedan en el README y en la ficha.
- Los códigos A1 a A4 a la vista. Las reglas se explican en «¿Cómo leer?», con su marca.
- El color ámbar del ritmo cuando pide más que la mejor hora: la mejor hora queda escrita al lado para comparar.

### Cómo se verifica

`verificar_v2.py`, en el cuartel, calcula los textos desde el gold y los compara con el prototipo en los 12 cortes de cada
página.
