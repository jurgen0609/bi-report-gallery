# Wireframe del reporte: producción de mina de Minera Cuprandes

Estado: **firmado por Jurgen** (2026-12-24, rediseño R8). Reemplaza al wireframe firmado el 2026-12-08. Cada página
responde preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las cifras de
referencia son las del [prototipo](prototipo.html), que las lee del gold con `herramientas/extraer_prototipo.py` y las
cuadra sin tolerancia con el manifiesto del generador. Lo que las firmas cambiaron de la spec está en sus enmiendas
(secciones 15 a 19).

El diseño vive en `estilo.json` y [chrome/](chrome/); los tokens, `tema-oscuro.json` y `vega-config.json` son sus derivados.

## Lienzo y chrome comunes

Plantilla `operativo` de layout-toolkit, modo oscuro, 1920x1080. El chrome sale de [chrome/spec.json](chrome/spec.json) y
es igual en las 2 páginas, salvo el nombre de la página y el ítem activo del riel. Las posiciones exactas están en
[zonas.json](chrome/salida/zonas.json).

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Riel | x 0 a 88 | monograma «C», «Cuprandes» y las páginas «Turno» (y 128) y «Equipos» (y 206), 72 x 62 desde x 8, la activa marcada | todo | un botón transparente sobre cada página |
| Nombres | x 136, y 24 | nombre de la página («Turno en curso», «Desvío por equipo») y, debajo, «Producción de mina, Cuprandes», con filete en x 374.3 | todo | nada |
| Titular | x 398.3, y 21, 1142.9 x 40 | titular de hallazgo, en una línea de 28 px | nada | el titular, desde una medida |
| «Restablecer filtros» | x 1589.2, y 24, 148 x 44 | ícono y texto | nada | el botón, con un marcador de la página |
| «¿Cómo leer?» | x 1761.2, y 24, 110.8 x 44 | ícono y texto | nada | el botón, que abre la ayuda |
| Turno y Corte | y 80 a 112; valores en x 186 (150 px) y x 415.5 (130 px) | el turno y la hora de corte elegidos | las etiquetas y la línea bajo cada valor | los valores, desde una medida, y un botón transparente sobre los dos que abre el selector |
| Contexto | x 577.5, y 80, 560 x 32 | «Toneladas métricas secas vs plan al corte» | nada | el texto, desde una medida |
| Contenido | x 136, y 128, 1736 x 904 | los visuales | nada | todo |
| Pie | y 1064 | «Página N de 2» al centro e «Información al 30/09/2026» a la derecha | los dos | nada |

## Reglas comunes

- **Superficie plana**, en oscuro, con el cobre como único acento. Lo que va en plan queda en gris. El ámbar y el rojo
  solo aparecen en los avisos y siempre con su forma: cuadrado para prioridad 1, círculo para prioridad 2 y triángulo
  para prioridad 3.
- **Lectura a unos 4 m en la página 1:** la lee el supervisor de turno en la sala de control. Las cifras principales
  miden 80 px y ninguna frase baja de 20 px.
- **Navegación propia.** La navegación de páginas de Power BI va apagada: se navega con el botón sobre cada ítem del riel.
- **Turno y hora de corte.** Un solo selector, que se dibuja como dos filtros. Por defecto, 30/09 A a las 14:00. Todo lo
  que pasa después del corte queda fuera de cada cifra. Es el único control del reporte.
- **Vocabulario.** El estado «Acarreo» se muestra como «Viaje cargado». El dato de origen conserva su nombre: solo cambia
  el texto en pantalla.
- **Datos sintéticos:** lo dicen el README y la ficha del sitio; el reporte no lo muestra.

## Página 1. Turno en curso

Preguntas: P1 (¿vamos al ritmo del plan del turno?), P2 (qué equipo está detenido o lento), P3 (dónde hay cola) y P4
(a qué ritmo hay que ir). Cada bloque es un visual HTML Content.

| Bloque | Posición | Qué muestra | A las 14:00 |
|---|---|---|---|
| Toneladas al corte | x 136, y 128, 1736 x 200 (con los dos bloques que siguen) | toneladas y desvío en % («vs plan») | 42,450 t; −5.2 % |
| Avance vs plan | mismo visual, al centro | barra del real, tramo que falta (rayado) o sobra con su corchete, desvío en t, plan al corte y plan del turno | −2,350 t; 44,800; 76,800 |
| Ritmo requerido | mismo visual, a la derecha | t/h que faltan, mejor hora cerrada y lo que falta para el plan del turno | 6,870 t/h |
| Variación por pala vs plan | x 136, y 344, 1736 x 356 | cascada horizontal del plan al real, una fila por pala, con su estado, sus toneladas y un ícono por camión en su frente | P-03 −1,435; P-04 −979; P-02 −146; P-01 +210 |
| Avisos por prioridad | x 136, y 716, 1128 x 316 | acción, motivo y toneladas del equipo | C-14, P-03, C-07 y P-04 |
| Camiones produciendo | x 1280, y 716, 592 x 316 | cifra, un ícono por camión y el desglose de los que no producen | 15 de 24 |

**Titular**, según el caso (90 caracteres como máximo; el más largo de los 324 cortes mide 68):

| Caso | Texto |
|---|---|
| Abierto, bajo el plan | Faltan 2,350 t para ir en plan, y 1,435 son de P-03 |
| Abierto, una pala pierde más que el total | P-04 va 2,679 t bajo su plan y las demás palas recuperan 762 |
| Abierto, sobre el plan con una pala atrás | El turno va 969 t sobre el plan, aunque a P-04 le faltan 2,210 |
| Abierto, sobre el plan sin palas atrás | El turno va {t} t sobre el plan y ninguna pala está atrasada |
| Cerrado, sobre el plan con una pala atrás | El turno cerró 6,528 t sobre el plan, aunque P-04 quedó 1,445 abajo |
| Cerrado, sobre el plan sin palas atrás | El turno cerró {t} t sobre el plan, con las 4 palas en plan |
| Cerrado, bajo el plan | El turno cerró {t} t bajo el plan, y {f} son de {pala} |
| Cerrado, una pala pierde más que el total | El turno cerró {t} t bajo el plan, y {pala} quedó {f} abajo |

**Ritmo requerido.** Debajo de la cifra van dos notas: «Mejor hora: {t} t, de {hora} a {hora}» y «Faltan {t} t en {n} h».
Con el turno abierto y el plan del turno ya alcanzado, la segunda dice «El plan del turno ya se cumplió» (pasa en 19/09 B
a las 06:00). Con el turno cerrado, el bloque pasa a «Mejor hora», con su cifra, el tramo y «Turno cerrado».

**Barra del turno.** La escala llega al plan del turno o al real, el que sea mayor, así que un turno sobre el plan no se
sale de la pista. Con el turno cerrado no se rotula el plan al corte: es el plan del turno.

**Cascada.** Las palas van de la que más pierde a la que más gana; en un empate, por código. La primera, si pierde, lleva
el cobre; las demás que pierden, gris claro, y las que ganan, gris. A la derecha del título: «Cada ícono es un camión en
el frente de la pala.»

**Avisos.** Filas de 62 px, con la marca de prioridad, el equipo, qué hacer, el motivo y las toneladas del equipo («sin
plan» si no tiene), y la leyenda de prioridad arriba. Motivos:

| Regla | Motivo |
|---|---|
| A1 | Detenido sin causa hace {min} min, en {lugar} |
| A2 | {n} camiones en cola, y el que más espera lleva {min} min |
| A3 | Viaje cargado {%} % más lento que los {min} min estándar de {rampa} |
| A4 | {estado} hasta las {hora}, faltan {min} min |

Un corte llega a 4 avisos como máximo (45 de los 324 cortes tienen alguno). Sin avisos, el bloque dice «Sin avisos a las
{hora}» y, debajo, «{pala} es la pala que más pierde, {t} t. Estado: {estado}, desde las {hora}.» o, si ninguna pierde,
«Las 4 palas van en plan o sobre él.»

**Camiones produciendo.** «{n} de 24», un ícono relleno por camión que produce y uno en contorno por cada uno que no, y el
desglose: «en cola», «en cola de descarga», «detenido», «en voladura», «en refrigerio», «en falla» y «en mantenimiento».

## Página 2. Desvío por equipo

Preguntas: P2, P3 y P5 (qué disponibilidad, uso y eficiencia deja el turno). La página 2 va oculta en la vista de lectura
(`HiddenInViewMode`); se llega por el riel.

| Bloque | Posición | Visual | Qué muestra | A las 14:00 |
|---|---|---|---|---|
| Toneladas al corte | x 136, y 128, 422 x 104 | HTML Content | toneladas, desvío en t y en % del plan | 42,450 t; −2,350 t; −5.2 % |
| Disponibilidad física | x 574, mismo tamaño | HTML Content | cifra y la de los otros turnos de la misma letra al mismo corte, sin color | 95.8 %; 87.9 % en los otros turnos A |
| Uso de la disponibilidad | x 1012, mismo tamaño | HTML Content | igual, con la eficiencia debajo | 92.9 %; 87.5 %; eficiencia 80.8 % |
| Espera más larga en cola | x 1450, mismo tamaño | HTML Content | la espera mayor con su lugar, en ámbar si hay aviso A2, y la media de la última hora; sin cola, «Sin cola» | 21.4 min, Frente P-03; media 1.7 min |
| Desvío por equipo vs plan | x 136, y 248, 1112 x 784 | HTML Content | los 28 equipos, del más atrasado al más adelantado; al final, el que no tiene plan | P-03 −1,435; P-04 −979; C-14 −341; P-01 +210 |
| Toneladas por hora y eventos | x 1264, y 248, 608 x 784 | Deneb en Vega | un trazo por hora del plan al real y, sobre el mismo eje, una fila por causa de evento ([ADR 0030](../../../docs/adr/0030-horas-y-eventos-en-un-eje.md)) | la voladura de las 09:40 coincide con horas bajo el plan |

**Titular**, según el caso:

| Caso | Texto |
|---|---|
| Algunos camiones bajo su plan | 20 de 23 camiones van bajo su plan y el más atrasado es C-14, con 341 t |
| Todos bajo su plan | Los 23 camiones van bajo su plan y el más atrasado es C-15, con 327 t |
| Uno solo | Solo 1 de 23 camiones va bajo su plan: C-14, con 562 t |
| Ninguno | Los {n} camiones con plan van en su plan o sobre él |

**Tabla.** Columnas: marca de prioridad, Equipo, Estado al corte, Dónde, Desde, t al corte, Desvío, «vs su plan al corte»
(barra), Ciclo medio y «t por hora» (línea). Filas de 24 px; la marca de prioridad reemplaza al código de la regla. La
barra lleva ámbar o rojo solo en las filas con aviso, y la leyenda de la tabla dice «Rojo y ámbar solo donde hay un
aviso.» Las líneas comparten escala por tipo de equipo. El plan al corte de un camión es el de la mina repartido entre los
camiones programados, y no se suma entre camiones ni con el de las palas.

**Toneladas por hora y eventos.** Arriba, un trazo por hora cerrada del plan al real, en cobre si quedó abajo y con su
brecha en t; la línea punteada es el plan de las 12 horas. Abajo, una fila por causa, en el orden en que empezaron, con
los eventos hasta el corte; el que sigue abierto llega hasta el corte, y un programado añade el tramo gris hasta su fin
previsto, como mucho hasta el fin del turno. Al corte, lo abierto de una causa que empezó en el mismo minuto es un solo
evento. Cada fila lleva como mucho un rótulo, con todo lo que sigue abierto en ella: hasta 3 equipos, sus códigos; más de
3, «{n} equipos»; siempre con «, en curso» (por ejemplo, «C-13, C-14, C-04, en curso»). Un evento cerrado se rotula solo
si es el único de su fila. Un evento de más de 3 equipos marca una franja sobre las dos partes. El subtítulo dice «{causa}
de las {hora}: coincide con {n} horas bajo el plan.» o «Cada trazo va del plan de la hora a lo que se movió.». Coincidir no
prueba que sean la causa. El tooltip de cada hora dice «{inicio} a {fin}: {t} t vs {plan} t de plan», y el de cada evento,
la causa, el equipo, desde cuándo y cuántos minutos.

## Overlays

- **Selector de turno y corte**, panel de 360 x 612 en x 186, y 120, que se abre desde Turno y Corte: un segmentador
  jerárquico «Turno ▸ hora» en lista, con el turno más reciente arriba. Se cierra con ✕ o con un clic fuera.
- **«¿Cómo leer?»**, panel de 440 px a la derecha (x 1480, alto 1080) con un velo de 45 % sobre la página y marcadores
  numerados (5 en la página 1 y 3 en la 2) que señalan cada bloque. La página 1 explica cómo cuenta una tonelada, el
  avance y el ritmo, la cascada, los avisos con sus 4 reglas y los camiones; la página 2, la guía de GMG, la tabla y las
  toneladas por hora. Cada panel cierra con sus casos normales (primera hora, última hora por el cambio de turno y
  mantenimiento que termina con el turno) o con los eventos en curso. Sin cifras del turno: no se desactualiza al cambiar
  el corte.
- **«Restablecer filtros»** vuelve a 30/09 A a las 14:00 en las 2 páginas y deja los paneles cerrados.

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (42,450), como se usa en Perú. Las medidas usan `PA Locale` y el spec de
  Deneb declara los mismos separadores.
- **Toneladas completas**, en enteros y con su unidad: 42,450 t y 6,870 t/h. En la sala se leen completas: no se abrevian
  con K.
- **Porcentajes y minutos** con 1 decimal bajo 100 y ninguno desde 100, salvo los minutos enteros (48 min). **Horas** en
  24 h (13:12).
- **Signos:** el desvío lleva siempre su signo, con el menos tipográfico (−2,350) y el más explícito (+210).

## Cómo se verifica

`verificar_v2.py`, en el cuartel, calcula los textos desde el gold y los compara con el prototipo en los 12 cortes de cada
página.

## Reglas de construcción

- El selector de turno y corte va sobre la tabla `Corte` desconectada
  ([ADR 0013](../../../docs/adr/0013-turno-y-corte-desconectados.md)), sin `general.filter` y con el estado inicial desde
  las medidas ([ADR 0015](../../../docs/adr/0015-selector-en-panel-y-navegacion-propia.md)).
- Todo gráfico en Deneb va en Vega ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)).
- Las cifras de este wireframe son la referencia del cuadre: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` en las 12 horas de corte del turno de referencia y los de dbt en los otros 26 turnos.
