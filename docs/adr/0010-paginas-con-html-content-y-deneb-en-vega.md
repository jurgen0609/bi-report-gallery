# ADR 0010: las páginas se dibujan con HTML Content y Deneb en Vega, sobre el chrome del nivel

- Estado: aceptada
- Fecha: 2026-12-08
- Tramo: V1 Finanzas, R5

## Contexto

El [wireframe](../../reportes/finanzas-banca/diseno/wireframe.md) firmado pide tarjetas con barras de varianza, un
estado de resultados con barras y alfileres, un puente con el eje recortado, el forecast rayado, dos overlays y un solo
control, el mes de cierre. La tecnología de cada bloque quedó como propuesta hasta construir las páginas.

## Decisión

- **Tarjetas, tabla, paneles y textos en HTML Content**, armados por medidas. Cobertura y desembolsos van dentro del
  HTML del panel de cartera.
- **Cinco gráficos en Deneb, escritos en Vega**: puente, acumulado del año, cierre del año, utilidad por mes y mora por
  producto. El rayado del forecast es un grupo con `clip` y reglas diagonales. Cada spec lleva `autosize: fit`, porque
  una marca que pasa medio píxel del lienzo agrega una barra de desplazamiento.
- **El puente no tiene tabla de palancas**: son 8 medidas en una fila y un `fold` en el spec (ADR 0009). El piso del
  eje sale de la medida `Puente Piso Eje` y el subtítulo del panel lo cita; «¿Cómo leer?» no nombra un valor.
- **Sin forecast publicado** (meses anteriores al último), el panel de cierre muestra «Real + PL del resto» y la nota
  de que el forecast se publica al cierre de setiembre. Las medidas base de ese panel quedan visibles en la carpeta
  «Cierre del año».
- **Overlays con marcadores**, uno para abrir y otro para cerrar cada overlay en cada página. Cierran con «Cerrar» o
  con un clic en el fondo y conservan el mes elegido.
- **Overlay de origen**: las columnas Python y SQL son literales del manifiesto y del prototipo; la columna DAX se
  calcula en vivo con `REMOVEFILTERS( MesCierre )`, así que no cambia con el mes elegido.
- **Una sola convención de cifras** (wireframe, «Formato de las cifras»): coma de miles, punto decimal, **M** para
  millones y **K** para miles. Las medidas escriben con la locale `es-PE` y los specs declaran los mismos
  separadores. `es-ES` se descartó: da coma decimal en el servicio y, en Power BI Desktop, toma los ajustes
  regionales de la PC. `pruebas/unitarias/test_formato_cifras.py` protege la convención.
- **Excepciones del BPA como anotación en la medida**: formato de entero en las medidas de texto y en los parámetros de
  año y mes, y medidas duplicadas en los tres colores del token que valen blanco.

## Alternativas

- Visuales nativos: no dan el rayado, la marca de corte del eje ni la tabla con barras y alfileres de la notación.
- Vega-Lite: no da el rayado recortado dentro de cada barra.
- Tabla desconectada para las palancas del puente: suma una tabla que solo sirve para dibujar un gráfico.
- Columna DAX del overlay escrita como literal: dejaría de probar que el modelo cuadra.

## Consecuencias

El reporte depende de dos visuales de AppSource, declarados en `publicCustomVisuals`: una organización que los bloquee
no ve las páginas. El cuadre de cifras no revisa los textos HTML ni los specs, que se comprueban en el servicio: cambio
de mes, overlays y tooltips (probados el 2026-12-08). Un cambio del manifiesto o del prototipo
obliga a actualizar los literales del overlay de origen, y `pruebas/unitarias/test_overlay_origen.py` falla si no.
