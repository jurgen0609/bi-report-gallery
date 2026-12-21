# Wireframe del reporte: planeamiento financiero de Plenabank

Estado: **firmado por Jurgen** (2026-12-21, rediseño visual de V1 Finanzas, sesión R3b). Reemplaza al wireframe firmado
en R3 (2026-12-07), que describe el reporte construido en R4 y R5: el PBIP sigue en
ese diseño hasta la reconstrucción. Cada página responde preguntas de la sección 4 de la [spec](../spec.md) y cada KPI de
la sección 5 tiene una casa. Las cifras de referencia son las del [prototipo](prototipo.html), que las lee del gold con
`herramientas/extraer_prototipo.py` y las cuadra sin tolerancia con el manifiesto del generador (21 de 21 cifras de
control). Las decisiones nuevas son D10 a D28 de la spec.

El diseño vive en [propuesta/](propuesta/) hasta la reconstrucción: `estilo.json`, `tokens.json`, `vega-config.json` y
`chrome/`. Los archivos vigentes del PBIP no se tocan.

## Dirección de arte

| Capa | Valor | Archivo |
|---|---|---|
| Marca | Plenabank: azul petróleo `accion` #07657D, tinta #112228, lienzo #F1F7F9 | `propuesta/estilo.json` |
| Modo | claro | ídem |
| Superficie | plana: cada bloque abre con un filete de tinta de 2 px, sin caja ni sombra | ídem |
| Radio | recto, 0 px | ídem |
| Riel | compacto, 88 px, con las 2 páginas, cada una con ícono y nombre (D20); Año y Mes van en la fila bajo el titular | `propuesta/chrome/spec.json` |

**Silueta, contra lo ya rediseñado.** V3 Comercial, de la misma marca, es flotante, con riel ancho que lleva 4 filtros,
una fila de 4 tarjetas y una franja horizontal de fotos. V4 Deserción es oscuro, con 885 puntos a todo el ancho y las
fotos en columna. V1 abre con un puente a 2/3 del ancho y una columna de indicadores en filas, y su página 2 es una
tabla con barras de diferencia y 4 fotos en cuadrícula. Comparten oficio (titular de hallazgo, ayuda numerada, fotos que
filtran), no esqueleto.

## Lienzo y chrome comunes

Plantilla `estrategico` de layout-toolkit con riel compacto, 1920x1080. El ícono del riel pide `layout-toolkit` 1.10.0,
que genera el chrome. El chrome es igual en las 2 páginas salvo
la página activa.

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Riel | x 0 a 88 | monograma «P», «Plenabank» y las páginas «Resultados» (y 128, ícono de un puente) y «Detalle» (y 206, ícono de una tabla), 72 x 62 desde x 8; la activa, en un bloque `accion` con una barra de tinta contra el borde | todo | un botón transparente sobre cada página, que conserva los filtros |
| Nombres | x 136, y 18, hasta el filete en x 504.5 | el nombre de la página («Resultados vs plan», «Estado de resultados y cartera») y, debajo, el del reporte: «Planeamiento financiero de Plenabank» (D25) | todo | nada |
| Titular | x 528.5, y 21, 1012.7 x 40 | titular de hallazgo, en una línea de 22 px, a la derecha del filete | nada | el titular, desde una medida |
| Filtros | y 80, alto 32; Año x 174.6, ancho 112; Mes x 357.9, ancho 176 | listas desplegables; la lista abierta sale debajo del campo | la etiqueta y el filete | el valor y la lista |
| Contexto | x 566, y 80, 990 x 32 | una línea con el período, las referencias y la unidad (D18) | nada | el texto, desde una medida |
| Botones | y 24, alto 44; «Restablecer filtros» x 1589, 148; «¿Cómo leer?» x 1761, 111 | restablecer y ayuda | el dibujo | el marcador de cada uno (ADR 0025) |
| Contenido | x 136, y 128, 1736 x 892 | dos columnas: x 136, 1149.4 de ancho, y x 1309.3, 562.7 de ancho | nada | todo |
| Pie | y 1046 | «Página N de 2» al centro y «Información al 30/09/2026» a la derecha (D28) | todo | nada |

La navegación nativa de Power BI va apagada ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)).

## Qué filtra a qué

| Al elegir | Cambia | No cambia |
|---|---|---|
| Mes | todo, en las 2 páginas: los flujos van de enero al mes y los saldos son los de fin de mes | |
| Año | nada: solo existe 2026, el año con plan y comparación (D12) | |
| Foto de producto (página 2) | titular, estado de resultados hasta la contribución y resultado de cada mes; en morosidad y desembolsos resalta la fila del producto y atenúa las demás; otro clic la quita (D13) | cobertura (es del banco) y la página 1 |
| Barras del puente, filas de indicadores, tabla, meses y barras de cartera | nada: solo reciben filtros | |
| Enlace de una lectura (página 1) | abre la página 2 con el producto que explica la palanca o, si es un rubro de gasto, con el banco (D21) | el mes |
| «Restablecer filtros» | setiembre de 2026, sin producto (ADR 0025) | |

## Reglas comunes

- **Notación:** real sólido (`marcaTinta`), plan en contorno, año pasado en `contexto` y proyección u otros ingresos por
  ocurrir en rayado. Verde y rojo (`bien`, `falla`) solo en diferencias, según si mejora o empeora: en la morosidad y en
  el gasto sobre ingresos, bajar es mejorar. Cada chip con color lleva su símbolo, un visto o un signo de admiración
  (D24). Una diferencia que redondea a cero va sin signo, color ni símbolo.
- **Atenuar:** lo no elegido baja su texto a `tintaSuave` y su barra a `contexto`; la opacidad solo se usa en las fotos.
  El texto sigue en AA.
- **Subtítulos:** el que concluye va en tinta y cuenta como prosa; el que solo guía, en `tintaSuave`.
- **Leyendas dibujadas:** la clave de cada trazo va como muestra con su nombre, a la derecha del título del bloque.
- **Foco por tamaño (D15, D18):** la frase nombra al producto o rubro que más pesa en millones de soles, aunque otro
  tenga peor porcentaje. Se dice su monto y no su parte de un total cuando otro producto puede compensarlo: en julio,
  Consumo provisionó 32.3 M de más y el banco, 25.5.
- **Narrativa (D19):** una frase completa por idea; sin punto y coma en titulares, subtítulos ni lecturas; los titulares
  de las 2 páginas no abren igual; cada variante es una frase entera, escrita aparte.
- **Títulos ejecutivos (D26):** páginas, secciones, gráficos y reversos llevan el nombre de lo que muestran, en 40
  caracteres o menos, sin verbo, mes ni punto final. El período lo dice la línea de contexto y el hallazgo, el titular o
  el subtítulo. Con un producto elegido se suma su nombre: «Estado de resultados: MYPE».
- **Lenguaje llano:** «Real», «Plan», «Año pasado», «Proyección», «Rentabilidad sobre el patrimonio», «Gasto sobre
  ingresos», «Mezcla de productos», «puntos» y «oct. a dic.». «vs», nunca «contra», en rótulos. Nada técnico a la vista: ni
  origen de los datos, ni cifras de control, ni «Datos de ejemplo» (D28). Titular de 90 caracteres o menos y 60 palabras de prosa o menos por estado.
- **Lo esencial siempre a la vista:** el reverso de una lectura (D21) suma el desglose; la conclusión y la acción están
  en el frente, que es lo que sale en el PDF.
- **Letras y números:** las lecturas del puente van con letras (A, B, C); los números son de los marcadores de «¿Cómo
  leer?».

## Página 1. Resultados vs plan

Preguntas: P1 (¿cumplimos la utilidad del plan?), P2 (¿qué palanca explica la brecha?), P4 (¿la eficiencia sostiene el
plan?) y P5 (¿cómo cerramos el año?).

Titular, según el lado de la brecha:

- Sobre el plan gracias a una sola palanca (D22): «El banco ganó {brecha} M más de lo planeado, pero sin {la palanca que
  más suma} iría {resto} M por debajo». Es así desde junio. Con setiembre: «El banco ganó 47.6 M más de lo planeado, pero
  sin una mejor tasa iría 79.2 M por debajo».
- Sobre el plan también sin ella: «El banco ganó {brecha} M más de lo planeado a {mes}, sobre todo por {la palanca que más
  suma}». Es así de enero a mayo, por «menores provisiones».
- Bajo el plan: «El banco ganó {brecha} M menos de lo planeado a {mes}, sobre todo por {la palanca que más resta}».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026) |
|---|---|---|---|---|---|
| Variación de utilidad neta vs plan | x 136, y 128, 1149.4 x 668 | puente de 8 barras; el eje parte del piso de la medida `Puente Piso Eje`, declarado en el subtítulo, y Plan y Real llevan la marca de corte; letras A, B y C sobre volumen, riesgo y gastos | Deneb | K8 | Plan 1,190.0; volumen −14.5; mezcla +4.4; tasa +126.9; riesgo −60.1; gastos −42.3; otros +33.2; real 1,237.6; piso 1,100 |
| Lecturas A, B y C | x 136, y 812, 1149.4 x 208 | 3 columnas: letra, palanca, cifra, evidencia, el responsable con su monto y, si la palanca resta, la acción (D15); tarjeta de 160 de alto con el desglose al reverso y, debajo, fuera de ella, el enlace a la página 2 (D21) | HTML Content las tarjetas; un botón por enlace | K8 | saldo promedio 38,509.6 vs 38,693.7; saldo al cierre 39,717.0 vs 39,200.0; desembolsos 14,755 vs 15,791; provisiones 538.1 vs 478.0; gasto operativo 1,627.8 vs 1,585.6; Empresas −495; Consumo −51.1; personal −23.4 |
| Indicadores clave | x 1309.3, y 128, 562.7 x 488 | 5 filas de 84 px: cifra, minigráfica de enero al mes con el plan punteado, y un chip vs el plan y otro vs el año pasado; las 3 razones llevan debajo sus 2 partes (D16) | HTML Content | K1 a K5 | utilidad 1,237.6 M (+47.6; +170.2); rentabilidad 18.6 % (+0.6; +0.8 puntos); colocaciones 39,717 M (+517; +2,333); morosidad 2.76 % (+0.26; −0.66 puntos); gasto sobre ingresos 41.3 % (−0.7; +0.9 puntos). Partes vs el plan: utilidad +4.0 % y patrimonio promedio +0.6 %; cartera atrasada +11.9 % y colocaciones +1.3 %; gasto +2.7 % e ingresos +4.5 % |
| Proyección de cierre 2026 | x 1309.3, y 640, 562.7 x 380 | cifra, 2 chips, 3 barras con el plan punteado, lo que depende de otros ingresos rayado, una nota y la utilidad por mes: la reciente, la requerida y la prevista, bajo «Utilidad mensual promedio» (D23) | HTML Content la cifra, la nota y el ritmo; Deneb las barras | K1 | 1,676.7 M (+56.7 vs el plan; +262.0 vs el año pasado); año pasado 1,414.7; plan 1,620.0; sin otros ingresos, 6.9 bajo el plan; por mes, 124.7 de jul. a set., 127.5 para cumplir el plan y 146.4 previstos |

**Cierre con un mes anterior a setiembre.** El banco publica su proyección al cierre de setiembre. Antes, la cifra es el
real al mes más el plan del resto, y el subtítulo lo dice: «Suma el real a julio y el plan de ago. a dic.».

**Frases de las lecturas (D15).** Solo lleva acción la palanca que resta.

| Lectura | Si resta | Si suma |
|---|---|---|
| A Volumen | «A {producto} le faltaron {monto} M de desembolsos.» y «Revisar su plan comercial.» Es un dato que acompaña: no se afirma que sea la causa del saldo | «El saldo promedio superó el plan.» |
| B Riesgo de crédito | «{Producto} provisionó {monto} M de más.» y «Ajustar su admisión y cobranza.» La evidencia suma el mejor acumulado del año | «Los 4 productos provisionaron menos de lo planeado.», «Solo {producto} provisionó más de lo planeado.» o «El banco provisionó menos de lo planeado.» |
| C Gastos | «El personal costó {monto} M de más.» y «Contener las contrataciones.»; gastos generales, «Renegociar los contratos de servicios.»; depreciación, «Diferir inversiones.» | «El gasto operativo quedó bajo el plan.» |

Las acciones salen de las decisiones que la sección 4 de la spec asigna a P2, P3 y P4.

**Reverso de cada lectura (D21).** Aparece al pasar el mouse o con un toque, y el ícono del encabezado lo anuncia. En el
reporte el teclado no llega a un HTML Content: el reverso solo suma el desglose y lo esencial queda en el frente
([ADR 0029](../../../docs/adr/0029-la-explicacion-sigue-al-medio.md)). Lleva su título, una barra por fila desde el cero y una segunda diferencia de contraste.

| Lectura | Filas | Diferencias | Título | Referencia (setiembre) |
|---|---|---|---|---|
| A Volumen | los 4 productos | saldo promedio vs plan; desembolsos vs meta | «Saldo y desembolsos por producto» | saldo: Empresas −248, MYPE −71, Consumo +26, Hipotecario +109; desembolsos: −495, −196, −207, −137 |
| B Riesgo de crédito | los 4 productos | provisiones vs plan; ingresos financieros vs plan | «Provisiones e ingresos por producto» | provisiones: Empresas −2.3, MYPE −20.8, Consumo −51.1, Hipotecario +14.2; ingresos: +22.2, +6.3, +58.2, +14.7 |
| C Gastos | personal, gastos generales y depreciación | vs plan; vs año pasado | «Gasto operativo por rubro» | vs plan: −23.4, −15.5, −3.4; vs año pasado: −65.1, −43.0, −9.5 |

**Ritmo por mes (D23).** El reciente es el promedio de los últimos 3 meses. El que hace falta es lo que resta del plan del
año entre los meses que quedan. El previsto es la proyección del banco o, antes de setiembre, el plan del resto. El
reciente va en verde con un visto si alcanza al que hace falta y en rojo con un signo de admiración si no.

## Página 2. Estado de resultados y cartera

Preguntas: P2, P3 (¿la calidad de la cartera va dentro de lo planeado?) y P4.

Titular:

- Banco: «Los 4 productos superan su mora prevista, pero el margen bruto va {brecha} M sobre el plan». Con setiembre,
  117 M. Cambia si la superan menos productos, ninguno, o si el margen va bajo el plan.
- Producto: «{Producto} aporta {brecha} M {sobre, menos que} su plan {, pero, y} su mora lo supera en {exceso} puntos».
  Con MYPE: «MYPE aporta 15.0 M menos que su plan y su mora lo supera en 0.6 puntos».

El mes no va en el titular: lo dice la línea de contexto.

| Bloque | Posición | Visual | Tecnología | KPI | Referencia (setiembre de 2026, sin producto) |
|---|---|---|---|---|---|
| Estado de resultados | x 136, y 128, 1149.4 x 554 | 13 líneas de 36 px, 4 totales en negrita: año pasado, plan, real y, vs cada uno, la diferencia en barra y en %; la misma escala en las 2 columnas de barras; el subtítulo nombra la línea que más resta vs el plan, sin contar el impuesto, que sube porque el banco gana más | HTML Content | K1, K5, K7 | margen bruto 2,998.0; 3,048.4; 3,165.2 (+116.8, +3.8 %); utilidad 1,067.4; 1,190.0; 1,237.6 (+47.6, +4.0 %) |
| Utilidad neta mensual | x 136, y 708, 1149.4 x 312 | 12 columnas: plan en contorno, real sólido, proyección rayada; la cifra arriba (bajo la barra si es negativa) y, debajo, la diferencia del mes y la ventaja acumulada sobre el plan, en gris la proyectada; el subtítulo cuenta cómo se movió (D17) | Deneb | K1 | enero 154.4 (+24.3); julio 88.1 (−25.9); setiembre 149.2 (+8.2); octubre 157.1, proyección. Ventaja acumulada: 93.9 en mayo, 39.4 en agosto, 47.6 en setiembre y 56.7 al cierre del año |
| Colocaciones por producto | x 1309.3, y 128, 562.7 x 320 | 4 fotos en 2 x 2 (269.3 x 92 cada una) con casilla, nombre y colocaciones; clic filtra | HTML Content con un botón por foto (D13) | K3 | Empresas 19,064 M; MYPE 3,892 M; Consumo 10,088 M; Hipotecario 6,672 M |
| Morosidad por producto | x 1309.3, y 462, 562.7 x 226 | una fila por producto y el banco: real sólido sobre el plan en contorno, raya del año pasado, cifra y 2 diferencias en puntos; el subtítulo dice qué producto suma más cartera atrasada sobre el plan (D18) | Deneb | K4 | Consumo, 46.0 de los 116.2 M atrasados de más. Empresas 1.34 % (+0.12); MYPE 6.49 % (+0.59); Consumo 4.01 % (+0.37); Hipotecario 2.77 % (+0.25); banco 2.76 % (+0.26) |
| Desembolsos por producto | x 1309.3, y 708, 562.7 x 226 | igual, con la barra como avance vs la meta: así el banco cabe en la misma escala; el subtítulo dice cuánto falta y a quién (D18) | Deneb | meta | faltan 1,035 M, 495 en Empresas. Empresas 5,427 (−8.4 %); MYPE 3,319 (−5.6 %); Consumo 4,225 (−4.7 %); Hipotecario 1,784 (−7.1 %); banco 14,755 (−6.6 %) |
| Cobertura de provisiones | x 1309.3, y 952, 562.7 x 68 | cifra y chip vs el año pasado; sin meta en el plan | HTML Content | K6 | 160 % (+4.6 puntos) |

**Con un producto elegido (D13).** La tabla muestra sus líneas hasta «Contribución de {producto}» y cierra con 3 líneas
de contexto, sin barra y en `tintaSuave`: «Los otros 3 productos», «Gastos centrales, otros e impuesto» y «Utilidad neta
del banco». Así se ve qué no se reparte y cómo se llega a la utilidad. Con MYPE en setiembre: contribución 390.5 (−15.0);
otros productos 2,039.7; sin repartir −1,192.6; utilidad 1,237.6. El gráfico mensual pasa a la contribución y puede
bajar de cero (Hipotecario, junio −0.8 y julio −4.1).

**La cobertura no baja a producto:** el modelo la calcula con una sola razón para toda la cartera, así que los 4
productos darían el mismo número.

## Overlay

- **«¿Cómo leer?»**: marcadores numerados en la esquina de cada bloque y un panel a la derecha (x 1480, 440 x 1080) con la
  misma numeración y los títulos de la página. Página 1: Variación de utilidad neta vs plan, Lecturas A, B y C, Indicadores
  clave, Proyección de cierre 2026, Filtros y período y Diferencias entre cifras. Página 2: Estado de resultados, Utilidad
  neta mensual, Colocaciones por producto, Morosidad, desembolsos y cobertura, Filtros y período y Contribución y utilidad. Sin cifras que dependan
  del filtro.

## Fotos

Las 4 fotos con licencia de V3 en formato propio de 560x192 ([fotos.json](fotos/fotos.json), créditos completos en
[fotos/CREDITOS.md](fotos/CREDITOS.md) y los autores que la licencia pide nombrar, al final de «¿Cómo leer?» de la página 2): Empresas, MYPE e Hipotecario (CC BY 2.0) y Consumo (CC0), de 13.9 a 22.3 KB.

## Lecturas que el reporte explica

Tres cifras parecen contradecirse; el reporte lo dice donde aparecen (decisiones de Jurgen, 2026-12-07):

1. **Gastos resta 42.3 y el gasto sobre ingresos mejora 0.7 puntos.** El gasto operativo va 2.7 % sobre el plan y los
   ingresos, 4.5 %. Lo dicen la fila de gasto sobre ingresos, la lectura C y «¿Cómo leer?».
2. **Volumen resta 14.5 y las colocaciones van 517 sobre el plan.** El puente usa el saldo promedio del año y el
   indicador, el de fin de mes. Lo dicen la lectura A y «¿Cómo leer?».
3. **El cierre depende de otros ingresos de oct. a dic.** La proyección lleva +63.6 en esa línea, que de enero a
   setiembre sumó −23.0. Sin ellos, el cierre queda 6.9 bajo el plan anual. Lo muestran el rayado de la barra y la nota.

## Formato de las cifras

- **Separadores:** coma de miles y punto decimal. **M** para millones; ningún monto va en miles.
- **Decimales (D27), una sola regla para montos, porcentajes y puntos:** por debajo de 100, sin contar el signo, un decimal
  (47.6, −60.1, 2.8 %); desde 100, ninguno (1,238, +127). El corte se mira después de redondear: 99.96 se escribe 100.
- **Referencias de este documento:** las tablas llevan más decimales que la pantalla porque son la referencia del cuadre.
- **Redondeo:** primero a 6 decimales y después a los visibles. La morosidad del banco cae en empates exactos (0.175 en
  abril, 0.215 en junio y 0.275 en agosto) que, sin ese paso, el error de punto flotante lleva a uno u otro lado.

## Verificación del prototipo (2026-12-21)

- `extraer_prototipo.py`: 21 de 21 cifras con su manifiesto.
- Con filtros, `docs/rediseno-visual/verificar_v1.py` (cuartel), con las cifras y las frases completas: 54 estados (9 meses en la página 1; 9 meses por el banco
  y cada producto en la página 2) contra un cálculo propio sobre el gold, sin tolerancia. El puente suma la brecha en los
  9 meses (C10).
- En esos 54 estados, la ayuda y las listas abiertas: titular de 87 caracteres como máximo, prosa de 60 palabras como
  máximo, jerga y lista negra en 0, sin punto y coma ni fórmulas de informe automático, títulos, decimales y textos técnicos según D26 a D28, ningún chip con color sin su símbolo, ningún texto cortado ni fuera de su bloque.
- Contraste AA de todo texto con su fondo; el más justo, 4.82.
- Con mouse, teclado y clics reales en un Edge sin ventana: sube solo el reverso señalado, sobre el enlace no queda ninguno
  y el enlace de riesgo abre la página 2 con Consumo y el mismo mes.
- Impresión a PDF: cada página en una hoja, con sus colores y el texto seleccionable.

## Reglas para la reconstrucción

- **Lo que filtra va en Deneb o en un botón por marcador**
  ([ADR 0025](../../../docs/adr/0025-lo-que-filtra-va-en-deneb.md)): las 4 fotos. Lo demás solo recibe filtros.
- **Las medidas base no cambian.** El puente, la contribución y la cartera ya responden al mes y al producto; lo nuevo son
  medidas de presentación. Las 3 líneas de contexto y las filas atenuadas ignoran el producto elegido.
- **Las frases salen de medidas de presentación**, una por texto, con todas sus variantes. El responsable se elige con el
  mayor exceso en millones. `Cartera Atrasada Plan` ya existe; el patrimonio promedio es una variable dentro de `ROE Real`
  y `ROE Plan`, así que su variación se calcula con la utilidad entre la rentabilidad, sin tocar esas medidas.
- **Reverso y enlace, medidos en Publish to Web** ([ADR 0029](../../../docs/adr/0029-la-explicacion-sigue-al-medio.md)): el
  reverso va en HTML Content con CSS (`:hover` y movimiento reducido) y la cabecera del visual apagada. El enlace llega a
  la página 2 con el producto del mes y conserva el mes.
- **El enlace es un botón nativo** con el texto desde una medida, fuera del área de la tarjeta: HTML Content no cambia de
  página y, sobre un botón, el mouse deja de estar en la tarjeta. Su acción es un marcador con el destino desde una
  medida; cada marcador lleva a la página 2, actúa solo sobre el segmentador de producto y tiene el `displayName` igual
  a su nombre. El botón declara su `tooltip`, porque sin él Power BI muestra «Haga clic aquí para seguir».
- **Página 1 sin producto:** el marcador de la foto actúa sobre un segmentador que no se sincroniza con la página 1.
- **El overlay de origen sale del PBIP (D28):** se quitan sus botones, sus marcadores y su medida en las 2 páginas, y
  `pruebas/unitarias/test_overlay_origen.py` deja de exigirlo a este reporte. C1 a C12 se siguen probando en `qa/`.
- **Antes de reconstruir** se mide el modelo en los 9 meses y en cada producto: `qa/cuadre.dax` hoy solo mide setiembre.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los valores de
  `prototipo/datos.json` en los 9 meses y en cada producto.
