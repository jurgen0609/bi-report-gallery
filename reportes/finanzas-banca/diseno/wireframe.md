# Wireframe del reporte: planeamiento financiero de Plenabank

Estado: **firmado por Jurgen** (2026-12-07, R3 de V1 Finanzas). Cada página responde preguntas de la sección 4 de la
[spec](../spec.md) y cada KPI de la sección 5 tiene una casa. Las cifras de referencia son las del
[prototipo](prototipo.html), que las lee del gold con `herramientas/extraer_prototipo.py` y las cuadra sin
tolerancia con el manifiesto del generador (21 de 21 cifras de control que muestra).

## Lienzo y chrome comunes

Plantilla `estrategico` de layout-toolkit, modo claro, 1920x1080 con grilla de 12 px. El chrome sale de
[chrome/spec.json](chrome/spec.json) con el tema del nivel y es igual en las 2 páginas:

| Zona | Posición | Contenido | Estático en el SVG | Lo pinta Power BI |
|---|---|---|---|---|
| Cabecera | y 0 a 72 | monograma, título, subtítulo, pestañas, hueco de 480 px y botón «¿Cómo leer?» | monograma, título, subtítulo y pestañas | selector de mes, leyenda, botón y un botón transparente sobre cada pestaña |
| Titular | y 96, alto 32, ancho completo | titular de hallazgo de la página | nada | el titular, desde una medida |
| Contenido | y 152 a 1020 | los visuales, sobre la grilla de [zonas.json](chrome/salida/zonas.json) | nada | todo |
| Pie | y 1044 a 1080 | fuente, página n de 2, «Origen y cifras de control» y fecha de corte | fuente y número de página | el enlace al overlay y la fecha de corte |

El hueco de cabecera del tema estratégico pasó de 180 a 480 px: la leyenda de la notación es del nivel, no de
este reporte, y no cabía junto al selector. Ningún otro reporte del nivel usaba el hueco.

Reajuste firmado por Jurgen el 2026-12-10 ([ADR 0016](../../../docs/adr/0016-marca-y-navegacion-propia.md)): la
cabecera lleva el monograma «P», el título «Planeamiento financiero», el subtítulo «Plenabank. Acumulado del año,
millones de soles» y las pestañas «Resultados frente al plan» y «Estado y cartera», iguales en las 2 páginas. La
navegación nativa de Power BI queda apagada.

Reglas comunes:

- **Mes de cierre** (selector del hueco, enero a setiembre de 2026, por defecto setiembre): fija el acumulado
  del año, el saldo de fin de mes y la fecha del titular. Es el único control del reporte.
- **Leyenda fija** a la derecha del selector: AC sólido, PL en contorno, PY en gris y FC rayado. En la cabecera
  oscura, los rellenos van en claro.
- **Verde y rojo solo en varianzas**, según si la cifra mejora o empeora (en morosidad y eficiencia, bajar es
  mejorar). El signo y el lado de la barra repiten la lectura sin color.
- **Saldos de fin de mes** (colocaciones, cartera atrasada, patrimonio): el del mes de cierre, nunca la suma.
- **Titulares de hallazgo**: una medida por página arma la frase con sus cifras (plantillas abajo).
- **Datos sintéticos**: lo dice el pie de cada página y el overlay de origen.

## Página 1. Resultados frente al plan (dirección E2)

Preguntas: P1 (¿cumplimos la utilidad del plan?), P2 (qué palanca explica la brecha), P5 (cómo cerramos el año).

Titular: «Utilidad {brecha} M {sobre o bajo} el plan a {mes}; {indicadores que van peor que el plan}».
Con setiembre: «Utilidad 48 M sobre el plan a setiembre; la mora es la única cifra que va peor que lo
previsto». Responde la pregunta principal sin un clic (prueba de los 5 segundos).

| Bloque | Posición | Visual | Tecnología | KPI | Referencia a setiembre |
|---|---|---|---|---|---|
| Tarjeta de utilidad | x 48, y 152, 345.6 x 216 | cifra grande, ΔPL y ΔPY con mini barra | HTML Content | K1 | 1,237.6; ΔPL +47.6 (+4.0 %); ΔPY +170.2 (+15.9 %) |
| Tarjeta de ROE | segunda de cinco columnas | igual | HTML Content | K2 | 18.6 %; ΔPL +0.6 pp; ΔPY +0.8 pp |
| Tarjeta de colocaciones | tercera | igual | HTML Content | K3 | 39,717; ΔPL +517 (+1.3 %); ΔPY +2,333 (+6.2 %) |
| Tarjeta de morosidad | cuarta, con borde rojo si va peor que el plan | igual | HTML Content | K4 | 2.76 %; ΔPL +0.26 pp; ΔPY −0.66 pp |
| Tarjeta de eficiencia | quinta | igual | HTML Content | K5 | 41.3 %; ΔPL −0.7 pp; ΔPY +0.9 pp |
| Puente del plan al real | x 48, y 392, 1208 x 628 | cascada con piso del eje calculado (1,100 en setiembre) y marca de corte | Deneb | K8 | Plan 1,190.0; volumen −14.5; mix +4.4; tasa +126.9; riesgo −60.1; gastos −42.3; otros +33.2; real 1,237.6 |
| Contexto del puente | bajo el puente, 4 líneas | texto desde medidas | HTML Content | K8 | ver «Lecturas que el reporte explica» |
| Acumulado del año | x 1280, y 392, 592 x 628 | líneas AC, FC punteado y PL con puntos huecos, franja del T4 | Deneb | K1 | Set 1,237.6; FC 1,676.7; PL 1,620.0 |
| Cierre del año | mismo panel, bajo las líneas | barras PL, FC, FC sin otros del T4 y PY | Deneb | K1 | 1,620.0; 1,676.7 (+56.7); 1,613.1 (−6.9); 1,414.7 |
| Riesgo del T4 | mismo panel, al pie | texto con filete rojo | HTML Content | K1 | 63.6 de otros ingresos en el T4 del FC; −23.0 de enero a setiembre |

Título del panel de cierre: «Cierre proyectado {FC} M, {brecha} {sobre o bajo} el plan; {otros del T4} dependen de
otros ingresos del T4».

## Página 2. Estado de resultados y cartera (dirección E1)

Preguntas: P2, P3 (¿la calidad de la cartera va dentro de lo planeado?) y P4 (¿la eficiencia sostiene el plan?).

Titular: «{La palanca que más suma} sostiene la utilidad; la mora supera el plan en {n} productos y los
desembolsos van {x} % {sobre o bajo} la meta». Con setiembre: «La tasa sostiene la utilidad; la mora supera el
plan en los cuatro productos y los desembolsos van 6.6 % bajo la meta».

| Bloque | Posición | Visual | Tecnología | KPI | Referencia a setiembre |
|---|---|---|---|---|---|
| Estado de resultados | x 48, y 152, 1208 x 868 | tabla de 9 líneas y 4 totales en negrita: PY, PL, AC, ΔPL y ΔPY con barra, ΔPL % y ΔPY % con alfiler | HTML Content | K1, K5, K7 | utilidad 1,067.4; 1,190.0; 1,237.6; margen financiero bruto AC 3,165.2 (ΔPL +116.8) |
| Utilidad por mes | x 1280, y 152, 592 x 422 | columnas AC, FC rayado y PL en contorno; valores bajo el plan en rojo | Deneb | K1 | bajo el plan en junio (109), julio (88) y agosto (137) |
| Cobertura | x 1280, y 598, mitad izquierda | cifra con ΔPY | HTML Content | K6 | 160 %; ΔPY +4.6 pp; sin meta en el plan |
| Desembolsos | mitad derecha | cifra con ΔPL y ΔPY | HTML Content | meta | 14,755; ΔPL −1,035 (−6.6 %); ΔPY −142 (−1.0 %) |
| Morosidad por producto | bajo las cifras, 4 filas | AC sólido sobre PL en contorno, con ΔPL | Deneb | K4 | MYPE 6.49 % (+0.59 pp); Consumo 4.01 %; Hipotecario 2.77 %; Empresas 1.34 % |

El título del panel de meses nombra los meses cerrados bajo el plan, como un tramo si son seguidos.

## Overlays

- **«¿Cómo leer?»**, panel lateral de 600 px a la derecha, abierto desde el botón de la cabecera: notación,
  verde y rojo, el puente y su eje recortado, una barra roja junto a una tarjeta en verde, el forecast y el T4, y
  hasta dónde baja el plan. Texto sin cifras: no se desactualiza al cambiar el mes.
- **«Origen y cifras de control»**, ventana central de 1400 x 880, abierta desde el pie: semilla, series del BCRP
  con su cita, corte, y C1 a C12 con su valor en Python (manifiesto), SQL (dbt) y DAX, y su estado. La columna DAX
  se calcula al último mes de cierre, no al elegido.

## Lecturas que el reporte explica

Tres cifras parecen contradecirse; el reporte lo dice donde aparecen (decisiones de Jurgen, 2026-12-07):

1. **Gastos resta 42.3 y la eficiencia mejora 0.7 pp.** El gasto operativo va 2.7 % sobre el plan y los ingresos,
   4.5 %. Lo dice la línea de Gastos bajo el puente y «¿Cómo leer?».
2. **Volumen resta 14.5 y las colocaciones van 517 sobre el plan.** El puente usa el saldo promedio del año
   (0.5 % bajo el plan) y la tarjeta, el de setiembre (1.3 % sobre él). Lo dice la línea de Volumen.
3. **El cierre depende de otros ingresos del T4.** El plan del T4 lleva +65.4 y el forecast +63.6 en otros
   ingresos y gastos, una línea que de enero a setiembre sumó −23.0. Sin ellos, el cierre queda 6.9 bajo el plan
   anual. Lo muestran la barra «FC sin otros del T4» y la nota del panel de cierre.

## Formato de las cifras

Una sola convención en textos, tablas, gráficos y tooltips:

- **Separadores:** coma de miles y punto decimal (1,237.6), como se usa en Perú. Las medidas usan la locale
  `es-PE` y los specs Deneb declaran los mismos separadores.
- **Abreviaturas:** **M** para millones y **K** para miles, siempre que la unidad acompañe a una cifra (titulares,
  tarjetas, frases y tooltips). No se usa «mill.» ni «mil». Los montos de este reporte van en millones de soles, que
  el subtítulo de cada página declara con palabras; ninguno va en miles, así que K no aparece. La tabla de control
  muestra los conteos completos.
- **Decimales de los montos:** 1. Van en enteros los titulares, las 12 barras mensuales y los saldos y flujos de
  cinco cifras (colocaciones y desembolsos). La tabla de control usa los decimales de cada cifra del manifiesto.
- **Porcentajes y puntos:** con espacio antes de `%` y `pp`. ROE y eficiencia con 1 decimal, morosidad con 2 y
  cobertura en enteros.

## Reglas para R4 y R5

- **El puente se calcula en DAX para cualquier mes de cierre**, con las fórmulas de K8; C10 se cuadra en
  setiembre contra la vista `banca_puente` y el manifiesto.
- **Con un mes de cierre anterior a setiembre**, el panel de cierre muestra el real al mes y el plan del resto,
  con las barras «Real + PL del resto» y la nota «el forecast se publica al cierre de setiembre»: el forecast
  guardado es el de setiembre.
- **Tecnología de cada bloque, confirmada en R5** ([ADR 0010](../../../docs/adr/0010-paginas-con-html-content-y-deneb-en-vega.md)):
  los gráficos Deneb van en Vega.
- **Las cifras de este wireframe son la referencia del cuadre**: el DAX tiene que dar los mismos valores que
  `prototipo/datos.json` en setiembre.
