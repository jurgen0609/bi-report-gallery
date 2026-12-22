# Wireframe del reporte: seguimiento comercial de Plenabank

Estado: **firmado por Jurgen** (2026-12-15, rediseño visual de V3 Comercial, sesión R3b). Reemplaza al wireframe firmado
en R3 (2026-12-11), que describe el reporte construido en R4 y R5: el PBIP sigue en ese diseño hasta la
reconstrucción. Cada página responde preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5
tiene una casa. Las cifras de referencia son las del [prototipo](prototipo.html), que las lee del gold con
`herramientas/extraer_prototipo.py` y las cuadra sin tolerancia con el manifiesto del generador (91 de 91 cifras de
control). Las decisiones nuevas son D27 a D33 de la spec.

El diseño vive en `estilo.json` y [chrome/](chrome/); los tokens, el tema y `vega-config.json` son sus derivados.

## Rediseño firmado por Jurgen el 2026-12-21

El [prototipo](prototipo.html) ya la dibuja, con el marco de [propuesta/](propuesta/). Lo que sigue a esta sección describe el
reporte publicado, vigente hasta la reconstrucción. Decisiones D34 a D38 de la spec. Cifras de setiembre de 2026, sin filtros.

| Pieza | Diseño | Referencia |
|---|---|---|
| Cabecera | página y reporte a la izquierda, filete en x 526.2, titular en x 550.2 y el contexto debajo | «A la red le faltaron 49.9 M para su meta de la semana, sobre todo en Lima Centro y Centro» |
| Riel | ancho, con ícono y nombre por página; conserva los 4 filtros | |
| Tarjetas | la de la semana abre su variación en operaciones y monto promedio | 348 M, 87.5 % de la meta; operaciones +2.2 % y monto promedio −9.6 % |
| Brecha vs meta por zona | barras desde cero por los millones que faltan o sobran; al lado, el avance de la semana y del mes; en color, las que nombra el titular | Lima Centro −20.5, Centro −15.1, Lima Norte −8.8, Sur −7.4, Lima Sur y Este −1.1, Norte +3.0 |
| Brecha del mes por agencia | con zona elegida: las 8 a las que más les falta y una línea con el resto | Lima Centro: LC-07 −11.1; «y 18 agencias más: a ninguna le faltan más de 3.6 M» |
| Llamadas del lunes | 2, en el mismo panel: cuánto faltó, qué cambió vs el año pasado y un cuadro por semana | Centro, por Empresas: 13.7 M, 6 operaciones vs 11; Lima Centro, por Empresas: 11.8 M, 28 vs 43; 9 de 12 semanas en las 2 |
| Tendencia y equipo | el titular cuenta las semanas en que se alcanzó la meta; las claves van como leyenda dibujada | «La red alcanzó su meta en 1 de las últimas 12 semanas, la del 14 al 20 de setiembre» |
| Ejecutivos | montos en miles, vs la mediana de sus pares | |
| Overlays | solo «¿Cómo leer?»: 6 entradas en la página 1 y 4 en la 2, con los créditos de las fotos al final | |
| Pie | «Página N de 2» e «Información al 30/09/2026» | |

**Variantes del titular de la página 1:** falta con 1, 2 o ningún responsable; meta cumplida, con el que quedó atrás si lo hay;
producto y zona elegidos; y 2025, sin meta. Cada una tiene una forma corta para no pasar de 90 caracteres.

**Verificación:** `verificar_v3.py` (cuartel), 401 estados contra un cálculo propio del gold, sin tolerancia: 4 meses por zona y
producto en las 2 páginas, y cada agencia. Titular de 90 caracteres o menos, prosa de 60 palabras o menos y contraste AA en todos.

## Dirección de arte

| Capa | Valor | Archivo |
|---|---|---|
| Marca | Plenabank: azul petróleo `accion` #07657D, tinta #112228, lienzo #F1F7F9 | `estilo.json` |
| Modo | claro | ídem |
| Superficie | flotante: tarjetas blancas con sombra de una capa sobre el lienzo | ídem |
| Radio | suave, 12 px | ídem |
| Riel | ancho, 248 px, con páginas y filtros | `chrome/spec.json` |

**Silueta, contra lo ya rediseñado.** V4 Deserción es oscuro y plano, con riel compacto de íconos, una franja de
puntos a todo el ancho y las fotos en columna. V3 es claro y flotante, con riel ancho que lleva los filtros, una
fila de 4 tarjetas con minigráfica, una franja horizontal de 4 fotos y 2 paneles iguales. Comparten oficio (titular
de hallazgo, ayuda numerada, fotos que filtran), no esqueleto. Queda escrito para V1 Finanzas, de la misma marca:
abre con su puente, no con otra fila de tarjetas.

## Lienzo y chrome comunes

Plantilla `ejecutivo-84` de layout-toolkit 1.9.0 con riel ancho, 1920x1080. El chrome sale de
[chrome/spec.json](chrome/spec.json) y es igual en las 2 páginas salvo la página activa.

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Riel | x 0 a 248 | monograma «P», «Plenabank», «Seguimiento comercial»; páginas; filtros; pie «Datos de ejemplo» | todo menos el valor de cada filtro | botón transparente sobre cada página y el valor de cada filtro |
| Páginas | «Metas de la semana» x 16, y 116; «Tendencia y equipo» x 16, y 164; 216 x 44 | navegación propia con la activa llena | las dos páginas y la marca | la acción de navegar, que conserva los filtros |
| Filtros | Año y 288, Mes y 360, Zona y 432, Agencia y 504; x 24, 200 x 40 | listas desplegables, con «Todas» en Zona y Agencia mientras no se elige; la lista abierta sale a la derecha del riel (x 236, 280 de ancho) | la etiqueta | el valor y la lista |
| Titular | x 272, y 24, 1257 x 72 | titular de hallazgo y bajada | nada | los dos, desde medidas |
| Botones | «Restablecer filtros» x 1553, 184 x 44; «¿Cómo leer?» x 1749, 147 x 44; y 24 | restablecer y ayuda | el dibujo | el marcador de cada uno (ADR 0025) |
| Contenido | x 272, y 108, 1624 x 936 | 4 columnas de 397 px en x 272, 681, 1090 y 1499 | nada | todo |
| Pie | y 1046 | «Origen y cifras de control» a la izquierda, «Página N de 2» al centro, «Datos al 30/09/2026» a la derecha | página | el enlace y la fecha |

La navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)).

## Qué filtra a qué

| Al elegir | Cambia | No cambia |
|---|---|---|
| Año o Mes (riel) | todo, en las 2 páginas: la semana es la última cerrada del mes (D27) | |
| Zona (riel) | tarjetas, fotos, titular, solicitudes; el ranking baja a sus agencias; tendencia | ejecutivos (dependen de la agencia), tiempo de respuesta, colocaciones |
| Agencia (riel, en las 2 páginas) | página 1: solo marca su fila del ranking; página 2: ejecutivos | las cifras de la página 1 (D22) |
| Foto de producto (página 1) | tarjetas, titular, ranking de zonas, solicitudes; otro clic la quita (D28) | ranking de agencias (D22), página 2 |
| Selector de producto (página 2) | tendencia (D30) | ejecutivos, tiempo de respuesta, página 1 |
| Barras del ranking, pasos de solicitudes | nada: solo reciben filtros (D29) | |
| «Restablecer filtros» | todo vuelve al inicio: 2026, setiembre, sin zona, producto ni agencia (ADR 0025) | |

## Reglas comunes

- **Año y Mes eligen la semana** (D27): la última semana cerrada cuyo último día hábil cae en el mes. Setiembre de
  2026 abre en la del 21 al 27/09; julio, en la del 27/07 al 02/08; agosto, en la del 24 al 30/08; setiembre de 2025,
  en la del 22 al 28/09. La semana en curso (del 28/09) solo aparece en la tendencia (D31).
- **Mes a la fecha:** el mes del último día hábil de la semana, hasta ese día (la del 21 al 27/09 llega al viernes
  25/09; la del 27/07 al 02/08 mide julio completo). La meta del mes se reparte por días hábiles.
- **Sin meta en 2025** (D9): «2025 no tiene meta», el ranking ordena por monto y la fila de referencia va sin barra.
  Sin año previo, una sola nota: «2025 no tiene meta ni año previo para comparar».
- **Madurez** (D24): con menos de 80 % de las solicitudes con respuesta, la tasa va en `tintaSuave`, sin comparación
  y con «Aún en evaluación: N % con respuesta». Lo atenuado baja el color del texto a `tintaSuave` y la opacidad
  solo de imágenes y marcas: el texto sigue en AA.
- **Notación:** real sólido (`accion`), meta en contorno o raya punteada, año pasado como raya, semana en curso
  rayada. Verde y rojo (`bien`, `falla`) solo en variaciones con signo; bajo 0.05 el chip va neutro y sin flecha.
- **Lenguaje llano:** «semana del 21 al 27/09» y no el número ISO; «contra el año pasado», «puntos», «monto
  promedio», «solicitudes que entraron» y «Datos de ejemplo». Titular de 90 caracteres o menos; unas 60 palabras de
  prosa por página.

## Página 1. Metas de la semana

Preguntas: P1 (¿llegamos a la meta de la semana y cómo va el mes?), P2 (¿qué zona, agencia o producto se quedó
atrás?) y P3 (¿falta demanda o falta aprobación?).

Titular (sujeto: «La red», la zona, el producto o «{producto} en {zona}»):

- Por zona: «{Sujeto} llegó al {avance} de su meta de la semana; {zona más atrás}, al {su avance}». Sin filtros:
  «La red llegó al 87.5 % de su meta de la semana; Centro, al 61.0 %».
- Con zona: «{Zona} llegó al {avance} de su meta de la semana; {agencia} va más atrás en el mes, con {avance}». Con
  Sur: «Sur llegó al 86.7 % de su meta de la semana; SUR-11 va más atrás en el mes, con 35.5 %».
- 2025: «La red desembolsó 376.1 M en la semana del 22 al 28 de setiembre; 2025 no tiene meta».

Bajada: «Semana del 21/09 al 27/09/2026, en millones de soles».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026, sin filtros) |
|---|---|---|---|---|---|
| Tarjeta 1 | x 272, y 120, 397 x 172 | cifra, minigráfica de 12 semanas con la meta punteada, avance y chip contra el año pasado, operaciones y monto promedio | HTML Content | K1, K2 | 347.6 M; 87.5 % de la meta: 397.4; ▼ 7.6 %; 12,924 operaciones, monto promedio 26.9 K |
| Tarjeta 2 | x 681 | cifra del mes a la fecha, columnas de las semanas del mes con su meta | HTML Content | K1 | «Desembolsado en setiembre, al 25/09»: 1,432.9 M; 94.9 % de la meta a la fecha: 1,510.1; 49,120 operaciones |
| Tarjeta 3 | x 1090 | solicitudes que entraron, minigráfica, chip contra el año pasado, % con respuesta | HTML Content | K3 | 26,405; ▲ 14.0 % contra 23,167; 90 % ya tiene respuesta: 23,713 |
| Tarjeta 4 | x 1499 | tasa de aprobación, minigráfica, chip en puntos | HTML Content | K4 | 60.1 %; ▼ 6.7 puntos contra 66.8 %; 14,252 de 23,713 con respuesta |
| Fotos de producto | y 342, 4 x (397 x 234) | foto, cifra, avance contra su meta con la marca de 100 %, chip contra el año pasado y casilla; clic filtra | HTML Content con botón por foto (D28) | K1 | Empresas 111.4 M, 76.0 %, ▼ 21.0 %; MYPE 86.9 M, 97.8 %, ▲ 6.3 %; Consumo 107.2 M, 94.5 %, ▲ 1.4 %; Hipotecario 42.0 M, 86.7 %, ▼ 11.5 % |
| Ranking | x 272, y 592, 806 x 440 | barras de menor a mayor contra la meta punteada, «Toda la red» arriba, columnas Semana y Mes; la más atrasada en color con «la más lejos de su meta» | Deneb | K1 | Toda la red 87.5 % (94.9 %); Centro 61.0 %, Lima Centro 82.1 %, Lima Norte 84.4 %, Sur 86.7 %, Lima Sur y Este 98.4 %, Norte 104.5 % |
| Solicitudes | x 1090, y 592, 806 x 440 | 4 pasos de la entrada al desembolso, cada uno sobre el anterior; en color la tasa que más cae | Deneb para las barras, HTML Content para las tasas | K3, K4, K5 | 26,405; 23,713 (90 %); 14,252 (60.1 %, ▼ 6.7 puntos); 12,112 (88.7 %, ▲ 0.1 puntos) |

**Ranking con zona elegida (D7, D21, D32).** Sus agencias por el avance del mes a la fecha (barra), con la semana
como punto; columnas Mes y Semana y la fila «Toda {zona}». Se muestran las 12 más atrasadas y una línea «y N
agencias más, todas sobre X % en el mes»; la agencia elegida en el riel reemplaza a la 12.ª si estaba fuera. El eje
tiene tope de 260 %: un punto que lo pasa va como triángulo en el borde y su cifra en la columna. En 2025, sin
meta, las agencias van por el monto de la semana, de menor a mayor, como las zonas («Desembolsado en la semana,
agencias de {zona}»).

## Página 2. Tendencia y equipo

Preguntas: P4 (¿qué ejecutivos van bajo sus pares?) y P5 (¿respondemos a tiempo?), con P1 en el tiempo.

Titular: «En 12 semanas, {lugar} cumplió entre {mínimo} y {máximo} de su meta semanal». Sin filtros: «En 12
semanas, la red cumplió entre 81.8 % y 107.1 % de su meta semanal». 2025: «En 12 semanas de 2025, la red desembolsó
entre {mínimo} M y {máximo} M por semana». Bajada: «Semanas del 06/07 al 27/09/2026, en millones de soles».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia |
|---|---|---|---|---|---|
| Tendencia | x 272, y 120, 1624 x 408 | 12 semanas cerradas hasta la elegida y, en setiembre de 2026, la semana en curso rayada contra su meta al corte; real en barra, meta en contorno, año pasado en raya, avance encima, la elegida con banda; selector Todos, Empresas, MYPE, Consumo, Hipotecario (D30) | Deneb | K1 | del 06/07 (91.9 %) al 21/09 (87.5 %); mínimo 81.8 % (del 10/08), máximo 107.1 % (del 14/09); en curso 95.3 % (227.2 de 238.4) |
| Colocaciones por zona | x 272, y 540, 1215 x 492, sin agencia | por zona, el avance como punto sobre la franja de su agencia más baja a la más alta, con la línea de 100 %; saldo, meta, avance y rango | Deneb | K7 | Red 39,717.0 de 39,200.0, 101.3 %, agencias de 97.0 % a 106.2 % |
| Ejecutivos | mismo lugar, con agencia | por ejecutivo, monto y operaciones contra la mediana de sus pares de cartera y zona, ventana fija del 31/08 al 27/09 (D23) | Deneb | K2 por ejecutivo | CEN-07: 10 ejecutivos; EJ0981, empresa, 3.03 contra 1.56 de mediana |
| Tiempo de respuesta | x 1499, y 540, 397 x 492 | de toda la red, por producto, con el subtítulo «Toda la red. En plazo; la raya, el año pasado»: barra del % en plazo con la raya del año pasado, chip en puntos, promedio de días; atenuado si está inmaduro | HTML Content | K6 | MYPE 83.5 % (▼ 4.5 puntos), 1.4 días (1.3); Consumo 81.7 % (▼ 6.1 puntos), 0.8 días (0.7); Empresas y Hipotecario aún en evaluación (40 % y 8 %) |

## Overlays

- **«¿Cómo leer?»**: marcadores numerados en la esquina de cada bloque y un panel a la derecha (x 1520, 400 x 1080)
  con la misma numeración. Página 1: Tarjetas, Productos, Avance por zona, Solicitudes, Filtros, y «Por qué no
  coinciden las desembolsadas». Página 2: Semanas, Equipo, Tiempo de respuesta, Filtros, y «Por qué no hay meta por
  ejecutivo». Sin cifras que dependan del filtro.
- **«Origen y cifras de control»** (x 272, y 96, 1624 x 872), desde el pie, en lenguaje llano: banco ficticio y datos
  de ejemplo a la escala del agregado «Empresas Bancarias» del BCRP; cómo avanzan las solicitudes (tasas supuestas,
  estados de HMDA); el corte; los créditos de las fotos; y las cifras de control con su valor, el origen, el
  prototipo y su estado.

## Fotos

De `docs/rediseno-visual/fotos/elegidas/`, recortadas a 640x180 con `herramientas/fotos.py` ([fotos.json](fotos/fotos.json),
créditos en [fotos/CREDITOS.md](fotos/CREDITOS.md)): Empresas (CC BY 2.0), MYPE (CC BY 2.0, recortada sobre las
canastas, sin personas), Consumo (CC0, sin la marca de la tarjeta) e Hipotecario (CC BY 2.0).

## Orden de las categorías

- **`Estado`**: 1 Desembolsada, 2 Aprobada sin desembolso, 3 Aprobada por desembolsar al corte, 4 Rechazada, 5
  Desistida en evaluación, 6 En evaluación al corte.
- **`Cartera`**: 1 Empresa, 2 Pyme, 3 Personas.
- **Zonas y productos** sin orden fijo en los rankings (ordenan por la cifra). En las listas, las zonas por nombre y
  los productos como en Finanzas: Empresas, MYPE, Consumo, Hipotecario.

## Formato de las cifras

- **Separadores:** coma de miles y punto decimal (1,432.9). **M** para millones y **K** para miles; nunca «mill.» ni
  «mil».
- **Decimales:** montos con 1 (ejecutivos y medianas con 2); conteos en enteros; avances y tasas con 1; el % con
  respuesta en enteros; días con 1.
- **Variaciones:** chip con flecha (▲ ▼) y el valor absoluto; en puntos para las tasas.

## Verificación del prototipo (2026-12-15)

- `extraer_prototipo.py`: 91 de 91 cifras con su manifiesto.
- Con filtros, `docs/rediseno-visual/verificar_v3.py` (cuartel): 190 estados (4 meses por zona y producto en la
  página 1, la tendencia por zona, producto y agencia en la página 2) contra un SQL propio sobre el gold, sin
  tolerancia; titular de 90 caracteres o menos y prosa de 60 palabras o menos en todos; jerga y lista negra en 0.
- Contraste AA: los 14 pares de `tokens.json` (el más justo, el chip desfavorable, 4.97).

## Reglas para la reconstrucción

- **Lo que filtra va en Deneb o en un botón por marcador** ([ADR 0025](../../../docs/adr/0025-lo-que-filtra-va-en-deneb.md)):
  las fotos y el selector de producto; las barras del ranking y los pasos no filtran.
- **Año y Mes** son segmentadores en el riel sobre columnas de la dimensión de semana; la semana elegida es una
  medida (D27), no un segmentador de semana.
- **Alcance de la página 1 (D22)**, **ventana de ejecutivos (D23)** y **madurez (D24)** siguen como en R5.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los valores de
  `prototipo/datos.json` en setiembre de 2026 y los del script de filtros en los demás estados.
