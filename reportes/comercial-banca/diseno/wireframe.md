# Wireframe del reporte: seguimiento comercial de Plenabank

Estado: **firmado por Jurgen** (2026-12-21, mejoras de impacto). Reemplaza al wireframe firmado el 2026-12-15 (rediseño
visual). Cada página responde preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de la sección 5 tiene una
casa. Las cifras de referencia son las del [prototipo](prototipo.html) en setiembre de 2026 sin filtros; el prototipo
las lee del gold con `herramientas/extraer_prototipo.py` y las cuadra sin tolerancia con el manifiesto del generador
(91 de 91 cifras de control). Las decisiones de este diseño son D34 a D38 de la spec; las anteriores siguen vigentes
donde D34 a D38 no las reemplazan.

El diseño vive en `estilo.json` y [chrome/](chrome/); los tokens, el tema y `vega-config.json` son sus derivados.

## Dirección de arte

| Capa | Valor | Archivo |
|---|---|---|
| Marca | Plenabank: azul petróleo `accion` #07657D, tinta #112228, lienzo #F1F7F9 | `estilo.json` |
| Modo | claro | ídem |
| Superficie | flotante: tarjetas blancas con sombra de una capa sobre el lienzo | ídem |
| Radio | suave, 12 px | ídem |
| Riel | ancho, 248 px, con ícono y nombre por página y los filtros | `chrome/spec.json` |

**Silueta, contra lo ya rediseñado.** V4 Deserción es oscuro y plano, con riel compacto de íconos, una franja de
puntos a todo el ancho y las fotos en columna. V3 es claro y flotante, con riel ancho que lleva los filtros, una
fila de 4 tarjetas con minigráfica, una franja horizontal de 4 fotos y 2 paneles iguales. Comparten oficio (titular
de hallazgo, ayuda numerada, fotos que filtran), no esqueleto. Queda escrito para V1 Finanzas, de la misma marca:
abre con su puente, no con otra fila de tarjetas.

## Lienzo y chrome comunes

Plantilla `ejecutivo-84` de layout-toolkit con riel ancho, 1920x1080. El chrome sale de
[chrome/spec.json](chrome/spec.json) y es igual en las 2 páginas salvo la página activa.

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Riel | x 0 a 248 | monograma «P» y «Plenabank»; «Páginas»; «Filtros» | todo menos el valor de cada filtro | botón transparente sobre cada página y el valor de cada filtro |
| Páginas | «Metas de la semana» x 16, y 116; «Tendencia y equipo» x 16, y 164; 216 x 44 | navegación propia con la activa llena, cada una con su ícono | las dos páginas | la acción de navegar, que conserva los filtros |
| Filtros | Año y 288, Mes y 360, Zona y 432, Agencia y 504; x 24, 200 x 38 | listas desplegables, con «Todas» en Zona y Agencia mientras no se elige; la lista abierta sale a la derecha del riel | la etiqueta | el valor y la lista |
| Cabecera, izquierda | x 272 | nombre de la página (24 px) y «Seguimiento comercial de Plenabank», con filete en x 526.2 | los dos y el filete | nada |
| Titular | x 550, y 18, 979 x 78 | titular de hallazgo y contexto debajo | nada | los dos, desde medidas |
| Botones | «Restablecer filtros» x 1553, 184 x 44; «¿Cómo leer?» x 1749, 147 x 44; y 19 | restablecer y ayuda | el dibujo | el marcador de cada uno (ADR 0025) |
| Contenido | x 272, y 108, 1624 x 936 | 4 columnas de 397 px en x 272, 681, 1090 y 1499 | nada | todo |
| Pie | y 1064 | «Página N de 2» al centro e «Información al 30/09/2026» a la derecha | los dos | nada |

La navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)). No hay
«Origen y cifras de control» ni «Datos de ejemplo» en el reporte (D38): el origen está en la spec y en el README.

## Qué filtra a qué

| Al elegir | Cambia | No cambia |
|---|---|---|
| Año o Mes (riel) | todo, en las 2 páginas: la semana es la última cerrada del mes (D27) | |
| Zona (riel) | titular, tarjetas, fotos, llamadas y solicitudes; la brecha baja a sus agencias; tendencia | ejecutivos (dependen de la agencia), tiempo de respuesta, colocaciones |
| Agencia (riel, en las 2 páginas) | página 1: solo marca su fila de la brecha; página 2: ejecutivos | las cifras y las llamadas de la página 1 (D22) |
| Foto de producto (página 1) | titular, tarjetas, brecha por zona, llamadas y solicitudes; otro clic la quita (D28) | brecha por agencia (D22), página 2 |
| Selector de producto (página 2) | tendencia (D30) | ejecutivos, tiempo de respuesta, página 1 |
| Barras de la brecha, pasos de solicitudes | nada: solo reciben filtros (D29) | |
| «Restablecer filtros» | todo vuelve al inicio: 2026, setiembre, sin zona, producto ni agencia (ADR 0025) | |

## Reglas comunes

- **Año y Mes eligen la semana** (D27): la última semana cerrada cuyo último día hábil cae en el mes. Setiembre de
  2026 abre en la del 21 al 27/09; julio, en la del 27/07 al 02/08; agosto, en la del 24 al 30/08; setiembre de 2025,
  en la del 22 al 28/09. La semana en curso (del 28/09) solo aparece en la tendencia (D31).
- **Mes a la fecha:** el mes del último día hábil de la semana, hasta ese día (la del 21 al 27/09 llega al viernes
  25/09; la del 27/07 al 02/08 mide julio completo). La meta del mes se reparte por días hábiles.
- **Sin meta en 2025** (D9): la brecha pasa a «Desembolsos por zona», ordena por monto y la fila de referencia va sin
  barra; no hay llamadas del lunes. Sin año previo, una sola nota: «2025 no tiene meta ni año previo para comparar».
- **Madurez** (D24): con menos de 80 % de las solicitudes con respuesta, la tasa va en `tintaSuave`, sin comparación
  y con «Aún en evaluación: N % con respuesta». Lo atenuado baja el color del texto a `tintaSuave` y la opacidad
  solo de imágenes y marcas: el texto sigue en AA.
- **Notación:** real sólido (`accion`), meta en contorno o raya punteada, año pasado como raya, semana en curso
  rayada. Verde y rojo (`bien`, `falla`) solo en variaciones con signo; bajo 0.05 el chip va neutro y sin flecha.
- **Lenguaje llano:** «semana del 21 al 27/09» y no el número ISO; «vs» año pasado, «puntos», «monto promedio»,
  «solicitudes recibidas». Titular de 90 caracteres o menos; unas 60 palabras de prosa por página.

## Página 1. Metas de la semana

Preguntas: P1 (¿llegamos a la meta de la semana y cómo va el mes?), P2 (¿qué zona, agencia o producto se quedó
atrás y a quién hay que llamar?) y P3 (¿falta demanda o falta aprobación?).

**Titular** (sujeto: «la red», la zona, el producto o «{producto} de {zona}»). Cada variante tiene una forma corta
para no pasar de 90 caracteres.

- Falta con 1 o 2 responsables (D37): «A {sujeto} le faltaron {monto} para su meta de la semana, sobre todo en
  {zonas}» (con zona elegida, «por {productos}»). Sin filtros: «A la red le faltaron 49.9 M para su meta de la semana,
  sobre todo en Lima Centro y Centro».
- Falta repartida: «..., repartidos entre N zonas» (o «productos»).
- Producto y zona elegidos: «{Producto} llegó al {avance} de su meta de la semana en {zona}, y le faltaron {monto}».
- Meta cumplida: «Meta de la semana cumplida en {sujeto}, con {monto} M de más», con el que quedó atrás si lo hay.
- 2025: «Lima Centro fue la zona con más desembolsos de la red en la semana: 110 M de 376 M».

Explica la falta una zona (o producto) si tiene la mitad o más, dos si la suman juntas y ninguna si está repartida
(D37). Lo que nombra el titular va en color en la brecha y en las fotos.

**Contexto:** «Semana del 21/09 al 27/09/2026 vs su meta y el año pasado. Montos en millones de soles.» En 2025: «...,
sin meta ni año pasado para comparar. ...».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026, sin filtros) |
|---|---|---|---|---|---|
| Tarjeta 1, «Desembolsos de la semana» | x 272, y 120, 397 x 172 | cifra, minigráfica de 12 semanas con la meta punteada, avance, chip vs año pasado y su variación en operaciones y monto promedio | HTML Content | K1, K2 | 348 M; 87.5 % de la meta: 397; ▼ −7.6 %; operaciones +2.2 % y monto promedio −9.6 % |
| Tarjeta 2, «Desembolsos del mes a la fecha» | x 681 | cifra, columnas de las semanas del mes con su meta | HTML Content | K1 | 1,433 M; 94.9 % de la meta a la fecha: 1,510; 49,120 operaciones al 25/09 |
| Tarjeta 3, «Solicitudes recibidas» | x 1090 | cifra, minigráfica, chip vs año pasado, % con respuesta | HTML Content | K3 | 26,405; ▲ +14.0 % vs año pasado: 23,167; 89.8 % ya tiene respuesta: 23,713 |
| Tarjeta 4, «Tasa de aprobación» | x 1499 | tasa, minigráfica, chip en puntos | HTML Content | K4 | 60.1 %; ▼ −6.7 puntos vs año pasado: 66.8 %; 14,252 de 23,713 con respuesta |
| Fotos, «Desembolsos por producto» | x 272, y 306 a 576, 4 columnas | foto, cifra, avance contra su meta con la marca de 100 %, chip vs año pasado y casilla; clic filtra | Deneb (D28, ADR 0025) | K1 | Empresas 111 M, 76.0 %, ▼ −21.0 %; MYPE 86.9 M, 97.8 %, ▲ +6.3 %; Consumo 107 M, 94.5 %, ▲ +1.4 %; Hipotecario 42.0 M, 86.7 %, ▼ −11.5 % |
| Brecha, «Brecha vs meta por zona» | x 272, y 592, 806 x 440 | barras desde cero: lo que falta a la izquierda y lo que sobra a la derecha, de la más atrasada a la más adelantada; fila «Toda la red» sin barra; columnas Semana y Mes; en color las que nombra el titular (D34). Sin tooltip | Deneb | K1 | «5 de 6 zonas bajo su meta». Toda la red −49.9 (87.5 %, 94.9 %); Lima Centro −20.5, Centro −15.1, Lima Norte −8.8, Sur −7.4, Lima Sur y Este −1.1, Norte +3.0 |
| Llamadas del lunes | parte baja del mismo panel (x 296, y 872, 758 x 160) | los 2 cruces de zona y producto a los que más les faltó: cuánto, qué cambió vs el año pasado y un cuadro por cada una de las 12 semanas (D36) | HTML Content | K1, K2 | Centro, por Empresas: 13.7 M, 6 operaciones vs 11; Lima Centro, por Empresas: 11.8 M, 28 vs 43; 9 de 12 semanas en las 2 |
| Solicitudes, «Avance de las solicitudes» | x 1090, y 592, 806 x 440 | 4 pasos de la entrada al desembolso, cada uno sobre el anterior; en color la tasa que más cae | Deneb para las barras, HTML Content para las tasas | K3, K4, K5 | 26,405; 23,713 (89.8 %); 14,252 (60.1 %, ▼ −6.7 puntos); 12,112 (88.7 %, ▲ +0.1 puntos) |

**Qué cambió en las llamadas:** «Cerró N operaciones vs M del año pasado.»; si las operaciones no bajaron y el monto
sí, «Su monto promedio fue de X K vs Y K del año pasado.»; si no, «Creció vs el año pasado, pero no alcanzó su meta.».
Sin ningún cruce bajo su meta: «Ninguna: todos llegaron a su meta de la semana.».

**Brecha con zona elegida (D35).** «Brecha del mes por agencia: {zona}»: las agencias por los millones que les faltan
en el mes a la fecha, columnas Mes y Semana y la fila «Toda {zona}». Se muestran 8 y una línea «y N agencias más: a
ninguna le faltan más de X M» (o «..., todas en su meta»); la agencia elegida en el riel reemplaza a la 8.ª si estaba
fuera. En 2025, sin meta, van por el monto de la semana, de mayor a menor, como las zonas.

## Página 2. Tendencia y equipo

Preguntas: P4 (¿qué ejecutivos van bajo sus pares?) y P5 (¿respondemos a tiempo?), con P1 en el tiempo.

**Titular:** cuenta las semanas en meta. «{Sujeto} alcanzó su meta en N de las últimas 12 semanas, la del {semana}» (o
«la más reciente, del {semana}»); con ninguna o con todas, «... en ninguna» o «... en cada una de las últimas 12
semanas». Sin filtros: «La red alcanzó su meta en 1 de las últimas 12 semanas, la del 14 al 20 de setiembre». 2025:
«{Sujeto} desembolsó entre {mínimo} M y {máximo} M por semana en las últimas 12 semanas».

**Contexto:** «Semanas del 06/07 al 27/09/2026. Montos en millones de soles.»

| Bloque | Posición | Visual | Tecnología | KPI | Referencia |
|---|---|---|---|---|---|
| Tendencia, «Desembolsos semanales vs meta» | x 272, y 120, 1624 x 408 | 12 semanas cerradas hasta la elegida y, en setiembre de 2026, la semana en curso rayada contra su meta al corte; real en barra, meta en contorno, año pasado en raya, avance encima, la elegida con banda; leyenda dibujada; selector Todos, Empresas, MYPE, Consumo, Hipotecario (D30) | Deneb | K1 | «La mejor semana llegó al 107 % y la más baja, al 81.8 %.»; en curso 95.3 % |
| Colocaciones, «Colocaciones vs meta por zona» | x 272, y 540, 1215 x 492, sin agencia | por zona, el avance como punto sobre la franja de su agencia más baja a la más alta, con la línea de 100 %; saldo al 30/09, meta, avance y rango; leyenda; «Elige una agencia para ver a sus ejecutivos.» | Deneb | K7 | Red 39,717 de 39,200, 101 %, agencias de 97.0 % a 106 % |
| Ejecutivos, «Ejecutivos vs sus pares: {agencia}» | mismo lugar, con agencia | por ejecutivo, monto y operaciones contra la mediana de sus pares de cartera y zona, ventana fija del 31/08 al 27/09 (D23); montos en miles (D38) | Deneb | K2 por ejecutivo | con la agencia elegida en el riel |
| Respuesta, «Tiempo de respuesta por producto» | x 1499, y 540, 397 x 492 | «Toda la red», por producto: barra del % en plazo con la raya del año pasado, chip en puntos y promedio de días; atenuado si está inmaduro; leyenda | HTML Content | K6 | MYPE 83.5 % (▼ −4.5 puntos), 1.4 días (1.3); Consumo 81.7 % (▼ −6.1 puntos), 0.8 días (0.7); Empresas y Hipotecario aún en evaluación (40.2 % y 8.2 %) |

## Overlays

Solo **«¿Cómo leer?»**: marcadores numerados sobre cada bloque y un panel a la derecha (x 1520, 400 x 1080) con la
misma numeración y «Cerrar». El velo y cada marcador también cierran. Sin cifras que dependan del filtro. Los textos
salen de `prototipo/overlays.js`.

| Página | Entradas numeradas | Cierre sin número | Al final |
|---|---|---|---|
| 1 | Indicadores, Desembolsos por producto, Brecha vs meta, Llamadas del lunes, Avance de las solicitudes, Filtros | Desembolsos y solicitudes | créditos de las fotos CC BY 2.0 |
| 2 | Desembolsos semanales vs meta, Colocaciones y ejecutivos, Tiempo de respuesta por producto, Filtros | Meta por ejecutivo | |

## Fotos

De `docs/rediseno-visual/fotos/elegidas/`, recortadas a 640x180 con `herramientas/fotos.py` ([fotos.json](fotos/fotos.json),
créditos en [fotos/CREDITOS.md](fotos/CREDITOS.md)): Empresas (CC BY 2.0), MYPE (CC BY 2.0, recortada sobre las
canastas, sin personas), Consumo (CC0, sin la marca de la tarjeta) e Hipotecario (CC BY 2.0).

## Orden de las categorías

- **`Estado`**: 1 Desembolsada, 2 Aprobada sin desembolso, 3 Aprobada por desembolsar al corte, 4 Rechazada, 5
  Desistida en evaluación, 6 En evaluación al corte.
- **`Cartera`**: 1 Empresa, 2 Pyme, 3 Personas.
- **Zonas y productos** sin orden fijo en la brecha (ordena por la cifra). En las listas, las zonas por nombre y los
  productos como en Finanzas: Empresas, MYPE, Consumo, Hipotecario.

## Formato de las cifras

- **Separadores:** coma de miles y punto decimal (1,433). **M** para millones y **K** para miles; nunca «mill.» ni
  «mil».
- **Decimales** (D38): uno como máximo bajo 100 y ninguno desde 100, con el corte medido después de redondear. Vale
  para montos, avances, tasas y porcentajes; los conteos van enteros.
- **Variaciones:** chip con flecha (▲ ▼) y el valor con su signo; en puntos para las tasas.

## Verificación

- **Prototipo** (2026-12-21): `docs/rediseno-visual/verificar_v3.py` (cuartel), 401 estados contra un cálculo propio
  del gold, sin tolerancia: 4 meses por zona y producto en las 2 páginas, y cada agencia; titular de 90 caracteres o
  menos, prosa de 60 palabras o menos y contraste AA en todos.
- **PBIP contra el prototipo** (2026-12-22): textos, color y geometría iguales en 260 estados de la página 1 y 56 de la
  página 2; cuadre del modelo de 37,820 cifras.
- **Contraste AA:** los 14 pares de `tokens.json` (el más justo, el chip desfavorable, 4.97).

## Reglas de construcción

- **Lo que filtra va en Deneb o en un botón por marcador** ([ADR 0025](../../../docs/adr/0025-lo-que-filtra-va-en-deneb.md)):
  las fotos y el selector de producto; las barras de la brecha y los pasos no filtran.
- **Año y Mes** son segmentadores en el riel sobre columnas de la dimensión de semana; la semana elegida es una
  medida (D27), no un segmentador de semana.
- **Quién explica la falta vive en una sola medida**, `LA Foco Metas`: la leen el titular, el color de las zonas y el
  de la foto del producto.
- **Alcance de la página 1 (D22)**, **ventana de ejecutivos (D23)** y **madurez (D24)** siguen vigentes.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los valores de
  `prototipo/datos.json` en setiembre de 2026 y los del script de filtros en los demás estados.
