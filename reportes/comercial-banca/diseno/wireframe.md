# Wireframe del reporte: seguimiento comercial de Plenabank

Estado: **firmado por Jurgen** (2026-12-11, R3 de V3 Comercial), sobre el prototipo publicado. R5 cambió cómo se
eligen la zona y la agencia (D25 y D26 de la spec): este documento describe lo construido y el prototipo conserva
la interacción firmada en R3. Cada página responde
preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las cifras de
referencia son las del [prototipo](prototipo.html), que las lee del gold con `herramientas/extraer_prototipo.py` y
las cuadra sin tolerancia con el manifiesto del generador (91 de 91 cifras de control: 45 de Comercial y 46 del
embudo). Con la firma entraron a la spec D21 a D24 (ranking de agencias, alcance, ventana de ejecutivos y madurez).

## Lienzo y chrome comunes

Plantilla `ejecutivo-84` de layout-toolkit con el tema táctico (cabecera de 96 px), modo claro, 1920x1080 con
grilla de 12 px. El chrome sale de [chrome/spec.json](chrome/spec.json) y es igual en las 2 páginas salvo la pestaña
activa:

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Cabecera | y 0 a 96 | monograma «P», título «Seguimiento comercial», subtítulo «Plenabank. Semana ISO, millones de soles», pestañas, filete, titular y botón «¿Cómo leer?» | monograma, título, subtítulo, pestañas y filete | el titular, el botón y un botón transparente sobre cada pestaña |
| Pestañas | «Metas de la semana» x 394.1, w 177.4; «Tendencia y equipo» x 579.5, w 175.6; y 28, h 40 | navegación propia, con la marca de la activa | las dos pestañas y la marca | la acción de navegar a la página, que conserva los filtros |
| Titular | x 811.1, y 20, 918.1 x 56, a la derecha del filete (x 787.1) | titular de hallazgo de la página | nada | el titular, desde una medida |
| Fila de filtros | y 106, h 40 | chips Semana (x 24, w 300), Zona (x 332, w 240), Producto (x 580, w 220) y Agencia (x 808, w 240); leyenda en x 1180, 716 x 40 | la etiqueta de cada chip | el valor de cada chip, su panel por bookmark y la leyenda |
| Contenido | x 24, y 168, 1872 x 876 (hasta y 1044) | los visuales, sobre la grilla de [zonas.json](chrome/salida/zonas.json): 4 columnas de 459 px (x 24, 495, 966 y 1437) con canaleta de 12 | nada | todo |
| Pie | y 1044 a 1080 | fuente y página a la izquierda; «Origen y cifras de control» y «Corte al 30/09/2026» en x 1372, 524 x 26 | fuente y número de página | el enlace al overlay y la fecha de corte |

La navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)). Cada
chip abre su panel con un bookmark ([ADR 0015](../../../docs/adr/0015-selector-en-panel-y-navegacion-propia.md),
[ADR 0021](../../../docs/adr/0021-chips-en-panel-con-la-agencia-sincronizada.md)).

Reglas comunes:

- **Semana** (chip, de la S01 de 2025 a la S40 de 2026, por defecto la S39): la etiqueta dice «S39, 21 al 27/09».
  La S40 va «en curso» y se mide contra su meta a la fecha (3 de 5 días hábiles, 238.4). La S01 de 2025 se marca
  «semana parcial» (D19).
- **Sin año anterior en la S01 de 2026** (D19): K1 a K6 van sin ΔPY y la tarjeta dice «Sin ΔPY: la S01 de 2025 es
  parcial». En una semana de 2025 dice «Sin ΔPY: 2024 no está en el reporte».
- **Sin meta en 2025** (D9): la tarjeta dice «2025 no tiene meta», el ranking ordena por el monto y la fila «Toda la
  red» no lleva barra (su monto aplastaría las demás).
- **Mes a la fecha:** el mes del último día hábil de la semana, hasta ese día (la S39 llega al viernes 25/09; la S31,
  que termina el domingo 02/08, mide julio completo). La meta del mes se reparte por días hábiles.
- **Zona y producto filtran todo.** La agencia se elige en su chip, vale en las 2 páginas y en la página 1 solo
  marca su fila del ranking (D22, D25). Si no es de la zona elegida, manda en la página 2 y el chip lo dice
  («CEN-07, de Centro»).
- **Paneles de los chips:** las semanas van de la más reciente a la más antigua y las de 2025 llevan el año
  («S39, 22 al 28/09/2025»); la lista de agencias sigue a la zona; un segundo clic en la fila marcada quita la
  selección. El panel de agencia de la página 1 suma «Ver sus ejecutivos ▸».
- **Notación:** real sólido (`principal`), meta en contorno (`tinta`), año anterior como raya (`serieSecundaria`) y
  la semana en curso rayada. Colores solo de `diseno/tactico/tokens.json`. Verde y rojo (`bien`, `falla`) solo en
  varianzas con signo.
- **Regla de madurez** (D24): con menos de 80 % de la cohorte decidida, la tasa va en `tintaSuave` (la marca con
  opacidad), con el aviso «Cohorte en evaluación: N % decidida» y sin ΔPY. Aplica a las tarjetas 3 y 4, al embudo y
  a K6.
- **Datos sintéticos**: lo dice el pie de cada página y el overlay de origen.

## Página 1. Metas de la semana (dirección T2)

Preguntas: P1 (¿llegamos a la meta de la semana y cómo va el mes?), P2 (¿qué zona, agencia o producto se quedó
atrás?) y P3 (¿falta demanda o falta aprobación?).

Titular, según la semana y los filtros (el sujeto es «La red», la zona, el producto o «{producto} en {zona}»):

- Semana cerrada: «{Sujeto} cerró la {semana} en {avance} de su meta; {fila más atrás del ranking} quedó en
  {su avance}». Con la S39: «La red cerró la S39 en 87.5 % de su meta; Centro quedó en 61.0 %». Responde la
  pregunta principal sin un clic (prueba de los 5 segundos).
- Con zona elegida: «{Zona} cerró la {semana} en {avance} de su meta; {agencia} es la agencia más atrás en el mes,
  con {avance del mes}». Con Centro: «Centro cerró la S39 en 61.0 % de su meta; CEN-07 es la agencia más atrás en
  el mes, con 52.5 %».
- Semana en curso: «La S40 va en 95.3 % de su meta a la fecha, con 3 de 5 días hábiles».
- Semana de 2025: «La red desembolsó 376.1 M en la S39 de 2025; 2025 no tiene meta».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia a la S39 |
|---|---|---|---|---|---|
| Tarjeta de desembolsos | x 24, y 168, 459 x 192 | cifra grande, barra real contra meta, avance, operaciones y ticket, ΔPY | HTML Content | K1, K2 | 347.6 M; 87.5 % de la meta: 397.4; 12,924 operaciones, ticket 26.9 K; −7.6 % contra 376.1 |
| Tarjeta del mes a la fecha | x 495, mismas medidas | cifra grande, barra contra la meta a la fecha y operaciones | HTML Content | K1 | «Mes a la fecha: setiembre, al 25/09»: 1,432.9 M; 94.9 % de la meta a la fecha: 1,510.1; 49,120 operaciones |
| Tarjeta de solicitudes | x 966 | ingresadas, barra del % decidida contra la marca de 80 % y ΔPY | HTML Content | K3 | 26,405; 90 % ya decidida, se compara desde 80 %; 23,713 decididas; +14.0 % contra 23,167 |
| Tarjeta de aprobación | x 1437 | tasa, barra con la marca del año anterior, aprobadas sobre decididas | HTML Content | K4 | 60.1 %; 14,252 aprobadas de 23,713 decididas; año anterior 66.8 %, −6.7 pp |
| Ranking de avance | x 24, y 372, 930 x 672 (columnas 1 y 2) | barras horizontales de menor a mayor, línea de 100 %, fila de referencia arriba, dos columnas de cifras | Deneb | K1 | Toda la red 87.5 % (mes 94.9 %); Centro 61.0 %, Lima Centro 82.1 %, Lima Norte 84.4 %, Sur 86.7 %, Lima Sur y Este 98.4 %, Norte 104.5 % |
| Embudo de la cohorte | x 966, y 372, 930 x 330 (columnas 3 y 4) | 4 barras de ingresadas a desembolsadas, % decidida, K4 y K5 contra el año anterior | Deneb para las barras, HTML Content para las tasas | K3, K4, K5 | 26,405; 23,713 (90 %); 14,252; 12,112. Aprobación 60.1 % (66.8 %, −6.7 pp); conversión 88.7 % (88.6 %, +0.1 pp) |
| Avance por producto | x 966, y 714, 930 x 330 | por producto: meta en contorno, real sólido y año anterior como raya; real, avance y ΔPY | Deneb | K1 | Empresas 111.4 de 146.6, 76.0 %, −21.0 %; MYPE 86.9 de 88.8, 97.8 %, +6.3 %; Consumo 107.2 de 113.5, 94.5 %, +1.4 %; Hipotecario 42.0 de 48.5, 86.7 %, −11.5 % |

**Ranking (D7, D21).** Sin zona elegida: las 6 zonas por el avance de la semana, de menor a mayor, con «Toda la
red» como fila de referencia; columnas «Semana» y «Mes». Con una zona en el chip Zona (D26): sus agencias por el avance del **mes a la
fecha** (barra), con la semana como punto; columnas «Mes» y «Semana» y la fila «Toda {zona}». Con Centro en la S39:
Toda Centro 78.0 % en el mes (61.0 % en la semana), de CEN-07 con 52.5 % (39.6 %) a CEN-01 con 106.3 % (71.7 %).
El eje se ajusta a la cifra mayor, con tope de 260 %: una barra que lo pasa se corta en el borde y un punto que lo
pasa va como flecha. En toda la red, el mes a la fecha de una agencia va de
35.5 % a 256.5 % y la semana, de 14.9 % a 544.1 %. La agencia elegida en
el chip queda marcada en esta lista. El clic en una fila no filtra: los subtítulos dicen «Elige una zona en el chip
Zona para ver sus agencias» y «Elige una agencia en el chip Agencia para ver sus ejecutivos» (D25, D26).

**Producto elegido.** Filtra las tarjetas, el ranking de zonas, el embudo y la tendencia; en el panel de producto
los demás van atenuados. Las agencias no bajan a producto (D22): con zona y producto elegidos, el ranking de
agencias muestra todos los productos y lo dice («Sin filtro de producto.»).

Con la S40, la tarjeta 3 da 15,631 ingresadas con 61 % decidida: la tarjeta 4 y el embudo van atenuados y sin ΔPY.

## Página 2. Tendencia y equipo (dirección T1)

Preguntas: P4 (¿qué ejecutivos van bajo sus pares?) y P5 (¿respondemos a tiempo?), con P1 en el tiempo.

Titular: «{Lugar}: de S28 a S39, el avance fue de {mínimo} ({semana}) a {máximo} ({semana}); la S40 va en {avance}
a la fecha». Sin filtros: «De S28 a S39, el avance fue de 81.8 % (S33) a 107.1 % (S38); la S40 va en 95.3 % a la
fecha».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia |
|---|---|---|---|---|---|
| Trece semanas | x 24, y 168, 1872 x 380 (ancho completo) | columnas de real, meta en contorno, año anterior como raya, S40 rayada contra su meta a la fecha; la semana elegida con una banda de fondo | Deneb | K1 | S28 91.9 % a S39 87.5 %; mínimo S33 81.8 % (368.6 de 450.7), máximo S38 107.1 % (425.7 de 397.4); S40 227.2 de 238.4 a la fecha (meta de la semana 409.4) |
| Ejecutivos contra sus pares | x 24, y 560, 1401 x 484 (columnas 1 a 3) | por ejecutivo, ordenado por cartera y monto: punto de monto y de operaciones sobre un eje con la mediana = 100 como raya, más las cifras | Deneb | K2 por ejecutivo | Ventana S36 a S39. CEN-07: 10 ejecutivos (1 de empresa, 2 de pyme y 7 de personas); EJ0981, empresa, 3.03 contra 1.56 de mediana y 7 operaciones contra 3.0 (12 pares en Centro) |
| Colocaciones por zona | mismo lugar, sin agencia elegida | por zona, el avance como punto sobre la franja de su agencia más baja a la más alta, con la línea de 100 % | Deneb | K7 | Red 39,717.0 de 39,200.0, 101.3 %, agencias de 97.0 % a 106.2 %; zonas de 100.4 % (Norte) a 102.4 % (Sur) |
| Tiempo de respuesta | x 1437, y 560, 459 x 484 (columna 4) | por producto: barra del % en estándar con la raya del año anterior, promedio de días y su estándar | HTML Content | K6 | Consumo 81.7 % (87.9 %, −6.1 pp), 0.8 días (0.7), estándar 1; MYPE 83.5 % (88.0 %, −4.5 pp), 1.4 días (1.3), estándar 2; Empresas atenuado, 40 % decidida; Hipotecario atenuado, 8 % decidida |

**Ventana de ejecutivos (D15, D23).** Fija, de S36 a S39: es la de las 4 semanas cerradas hasta la S39 y la S40.
Con otra semana elegida la ventana no se mueve y el subtítulo del panel suma «La ventana es fija: vale para la S39
y la S40». Los pares son los ejecutivos de la misma cartera y zona (grupos de 12 a 182). No hay meta por ejecutivo:
el panel dice «contra la mediana de sus pares». El pie del panel dice cómo volver a las colocaciones: quitar la agencia en el chip Agencia.

**Colocaciones (K7).** Saldo de setiembre de 2026, el último mes del período (un saldo no se suma en el tiempo): no
cambia con la semana y el subtítulo lo dice.

## Orden de las categorías

R4 crea la columna de orden en el modelo (pendiente de R2: `Estado` y `Cartera` llegan sin ella):

- **`Estado`**, en el orden del embudo y de la tabla de la sección 7 de la spec: 1 Desembolsada, 2 Aprobada sin
  desembolso, 3 Aprobada por desembolsar al corte, 4 Rechazada, 5 Desistida en evaluación, 6 En evaluación al corte.
- **`Cartera`**: 1 Empresa, 2 Pyme, 3 Personas (el orden del panel de ejecutivos).
- **Zonas y productos** sin orden fijo en los rankings (ordenan por la cifra). En los paneles y chips, las zonas por
  nombre y los productos como en Finanzas: Empresas, MYPE, Consumo, Hipotecario.

## Overlays

- **«¿Cómo leer?»**, panel lateral a la derecha (x 1176, y 96, 744 x 984), abierto desde el botón de la cabecera:
  notación; semana ISO, con la S01 de 2025 como semana parcial; meta de la semana y meta a la fecha; mes a la fecha;
  cohorte de ingreso contra fecha de desembolso (por qué las desembolsadas del embudo no son las operaciones de la
  tarjeta); cohortes sin madurar; los seis estados; el ranking de agencias por el mes a la fecha, y ejecutivos sin
  meta propia, contra la mediana de sus pares en la ventana S36 a S39. Texto sin cifras que dependan de la semana.
- **«Origen y cifras de control»**, ventana central (x 200, y 120, 1520 x 900), abierta desde el pie: semilla,
  parámetros del embudo (sección 8 de la spec), la cita de HMDA, el corte y las 46 cifras de control C10 a C13 con
  su valor en Python (manifiesto), SQL (dbt) y DAX en vivo, sin la selección de los chips, y su estado. C1 a C8 se
  citan como cuadradas en el cuadre del modelo; C9 y C14 son pruebas de dbt y C15, del gate de datos.

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (1,432.9), como se usa en Perú. El prototipo formatea con en-US; en
  R4, las medidas y los specs Deneb fijan los mismos separadores.
- **Abreviaturas:** **M** para millones y **K** para miles cuando la unidad acompaña a la cifra (tarjetas,
  titulares, tooltips). Nunca «mill.» ni «mil». El ticket va en miles (26.9 K).
- **Decimales:** montos con 1 (los de ejecutivos y medianas, con 2); conteos en enteros; avances y tasas con 1;
  el % decidida en enteros; días de respuesta con 1.
- **Porcentajes y puntos:** con espacio antes de `%` y `pp`. Las varianzas llevan signo (−7.6 %, +0.1 pp).

## Reglas para R4 y R5

- **La meta semanal y la del mes a la fecha son medidas**, con el prorrateo por días hábiles de la sección 6 de la
  spec; C1 a C4 y C7 se cuadran en DAX contra el manifiesto.
- **Alcance de la página 1 (D22):** las cifras bajan hasta zona y producto. La agencia va en un chip sincronizado
  con la página 2 (D25) y el ranking de agencias no se filtra por producto.
- **Ventana de ejecutivos (D23):** S36 a S39, fija; no depende del chip Semana. El panel lo dice fuera de la S39 y la
  S40.
- **Madurez (D24):** una medida de % decidida de la cohorte y el umbral de 80 % como constante del modelo; debajo del
  umbral, las medidas de ΔPY de K4 a K6 devuelven vacío y el formato condicional atenúa la tasa.
- **Vacíos que se leen:** ΔPY vacío en la S01 de 2026 (D19) y meta vacía en 2025 (D9), con el texto de la tarjeta.
- **Tecnología de cada bloque, confirmada en R5**
  ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)): los gráficos Deneb van en Vega.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` en la S39 (y en la S40 para la meta a la fecha).
