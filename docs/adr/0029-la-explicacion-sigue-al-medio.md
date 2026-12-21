# ADR 0029: la explicación sigue al medio, y el reverso es un detalle para el mouse

- Estado: aceptada
- Fecha: 2026-12-21
- Tramo: V1 Finanzas, R8 paso 2

## Contexto

El rediseño de V1 Finanzas (D21) pone el desglose de cada lectura al reverso de su tarjeta y un enlace que abre la
página 2 con el producto que explica la palanca, que cambia con el mes. Las tarjetas son HTML Content, que no filtra
([ADR 0025](0025-lo-que-filtra-va-en-deneb.md)), y ninguna de las 2 piezas estaba probada en Publish to Web. Antes de
reconstruir se midieron en un informe de prueba de 2 páginas (copia de `cero-tactico` con 4 productos inventados),
publicado con su código el 2026-12-21 y borrado al terminar. Se usó el enlace anónimo, con el mouse y el teclado reales
en Chrome y con el toque y el movimiento reducido emulados por CDP en Edge:

| Medición | Resultado |
|---|---|
| Mouse sobre la tarjeta B | Sube solo su reverso: 49,890 píxeles en B y 0 en A y C |
| Mouse fuera, a los 10 s | 0 píxeles de diferencia con la página al abrir |
| Cabecera del visual | No aparece sobre el reverso (`visualHeader` apagado) |
| «¿Cómo leer?» abierto, con el mouse sobre la tarjeta | El velo queda encima: 0 píxeles de diferencia |
| Movimiento reducido | La transición del reverso pasa de 0.16 s a 0 s dentro del iframe |
| Toque | Un toque abre el reverso, y un toque fuera del visual no lo cierra |
| Teclado | Tab, Ctrl+Flecha derecha y Enter llegan al contenedor del visual y a los botones, nunca a la tarjeta |
| Enlace con el destino del marcador por medida | Enero llega con su producto y Enero; Febrero, con el suyo y Febrero |
| Enlace con un marcador fijo | Llega con su producto, también con Enter desde el teclado |
| «Restablecer filtros» después del enlace | Producto y mes en «Todos», y la página 1 igual a la inicial (0 píxeles) |

El `<style>` con `:hover`, `:focus` y `@media (prefers-reduced-motion)` funciona dentro de HTML Content, en Desktop y en
Publish to Web. El botón nativo, al pasar el mouse, muestra «Haga clic aquí para seguir» si no declara su propio texto.

## Decisión

- **Lo esencial va a la vista en todo medio.** La conclusión, el responsable, la acción y el enlace de una lectura nunca
  dependen del mouse. En sala, en PDF o en una pantalla de turno se lee todo sin interactuar.
- **El reverso es un detalle para el mouse, en escritorio.** Va en HTML Content con CSS (`:hover`, `@media
  (prefers-reduced-motion)`) y solo suma un desglose que no está en la página. No lleva nada que el lector necesite para
  decidir: el teclado no llega a él y, en táctil, se abre pero no se cierra tocando fuera.
- **El enlace al detalle es un botón nativo con acción Marcador**, fuera de la tarjeta. Su destino sale de una medida que
  devuelve el nombre del marcador del producto del mes, y su texto, de otra medida que nombra ese producto. Cada marcador
  lleva a la página 2 y actúa solo sobre el segmentador de producto (`applyOnlyToTargetVisuals`), así que el mes elegido
  se conserva. El botón declara su `tooltip`.
- **El nombre y el `displayName` del marcador de un enlace son iguales**, para que la medida de destino sirva sin
  depender de cuál de los dos lee el servicio.

## Alternativas

- **El desglose en un panel que se abre con clic:** llega con teclado, toque y mouse, pero suma 3 paneles, 6 marcadores
  y sus botones a la página 1, y pierde la lectura inmediata del hover. Se descartó porque el desglose no es esencial y
  el enlace, que sí es la ruta al detalle, funciona con teclado.
- **El reverso y además un botón «Ver desglose» con panel:** cubre todos los medios, pero duplica el desglose y su
  mantenimiento.
- **Un botón por producto, apilados:** un botón no se oculta por medida y el de arriba recibe siempre el clic.
- **Obtener detalles desde la tarjeta:** pide un punto elegido en un visual, y HTML Content no selecciona.
- **Un marcador de página completa por producto:** devolvería el mes guardado en el marcador, no el que eligió el lector.

## Consecuencias

- V1 reconstruye sus 3 lecturas con el reverso en HTML Content y un botón de enlace por lectura, con su `tooltip`. Las
  frases de D21 y del wireframe dicen «con el mouse o un toque», no «con el teclado».
- P1 ITSM puede abrir las fases del tiempo medio al reverso con la misma regla: la cifra y su conclusión quedan a la vista.
- La prueba en el servicio de cada reporte con reverso mide el hover y el regreso a 0 píxeles. La de cada enlace mide
  2 meses con distinto foco y el mes que llega a la página 2.
- Un lector de teclado no ve el desglose del reverso. Si un reporte llega a necesitarlo, el desglose pasa a un panel con
  clic y esta decisión se revisa.
