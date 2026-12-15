# ADR 0025: lo que filtra va en Deneb, HTML Content solo recibe y el restablecer es un marcador

- Estado: aceptada
- Fecha: 2026-12-14
- Modificada: 2026-12-15, V4 Deserción, R6
- Tramo: Rediseño visual, F3b

## Contexto

El rediseño pide tarjetas con foto que filtran (una por categoría) y gráficos que filtran a los demás visuales. El
[ADR 0010](0010-paginas-con-html-content-y-deneb-en-vega.md) puso las tarjetas en HTML Content, y un HTML Content no filtra. Antes de
reconstruir los reportes se midió en el servicio con un informe de prueba (`rediseno-f3b`, 1,000 ventas, 4 categorías,
8 fotos), en la vista de lectura y en Publish to Web como visitante anónimo, con clics reales:

- Un clic en una tarjeta de categoría hecha en Deneb, con su foto, filtra los KPI y las barras (258.8K a 54.4K y de 1,000
  a 217 ventas con una categoría elegida).
- Un clic en una barra de otro Deneb filtra a los demás visuales y reemplaza la selección anterior; combinado con un
  slicer de mes, los dos filtros se suman (32.6K y 124 con enero y febrero más una categoría).
- Un clic en un HTML Content no cambia nada: ningún visual se filtra.
- La acción «Limpiar todos los segmentadores» limpia los slicers y deja marcada la selección de un gráfico Deneb. Un
  marcador sin filtros ni selecciones limpia todo.
- Ocho fotos recortadas a 640 por 192 y comprimidas a 22,669 bytes o menos (30,251 caracteres en base64) caben en una
  celda del modelo, cargan y se dibujan en el servicio.

## Decisión

- **Lo que filtra va en Deneb.** Las tarjetas con foto que eligen una categoría y los gráficos que filtran son specs
  Deneb con `enableSelection`. El button slicer nativo con imágenes no se probó: solo era el respaldo si Deneb fallaba.
- **HTML Content solo recibe.** Queda para KPI, tablas, paneles y textos que no filtran. Esto ajusta el alcance del ADR
  0010: sigue valiendo para lo que dibuja, no para lo que se hace clic para filtrar.
- **El botón «Restablecer» es un marcador** sin filtros ni selecciones, nunca la acción «Limpiar todos los
  segmentadores». El marcador deja los slicers en «Todas» y apaga la selección de los gráficos.
- **El marcador declara ocultos los visuales que su página arranca ocultos** (`display.mode: hidden`), porque el servicio
  muestra los que un marcador de página completa no lista, aunque su `visual.json` diga `isHidden`. En Deserción, sin
  esa declaración, «Restablecer filtros» abrió a la vez los dos overlays de la página 1. Se descartó acotarlo con
  `applyOnlyToTargetVisuals`, porque cambia el alcance del borrado de filtros y de selecciones ya probado, y
  `suppressDisplay`, porque no se sabe si deja de limpiar la selección cruzada.
- **Las fotos viven en una tabla del modelo**, una fila por foto con la imagen como texto base64, de 23 KB o menos, con su
  crédito en el archivo `CREDITOS.md` que escribe `herramientas/fotos.py`.

## Alternativas

- Mantener la tarjeta en HTML Content y filtrar con un botón nativo encima: duplica el elemento y desalinea el clic de
  lo que se ve.
- Button slicer nativo con imágenes: no se probó, porque el camino con Deneb funcionó en el servicio y en Publish to Web.
- Restablecer con la acción «Limpiar todos los segmentadores»: deja la selección de un gráfico Deneb, con los KPI
  todavía filtrados.
- Partir cada foto en varias filas y unirlas con una medida DAX: no hace falta, la foto más pesada ocupa unos 30 mil
  caracteres y la celda admite unos 32 mil.

## Consecuencias

Cada reporte con tarjetas que filtran necesita un marcador de restablecer por página con filtros o selección, y su
prueba de navegación debe cubrir el botón. `pruebas/unitarias/test_marcadores.py` vigila que todo marcador de página
completa declare ocultos los visuales que su página arranca ocultos. `herramientas/fotos.py` y `pruebas/unitarias/test_fotos.py` protegen el tope de 23 KB, la licencia
abierta y el crédito de cada foto. Un HTML Content al que se le pida filtrar se rehace como Deneb. La sombra, el radio y
el fondo de los contenedores no pasan por este ADR: el comodín del tema no los dibuja en el servicio y se declaran por
visual, como lo anota la bitácora de `docs/planes/rediseno-visual.md` en su entrada de F3b.
