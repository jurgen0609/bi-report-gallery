# ADR 0033: las tablas por servicio van en HTML Content, con un botón por fila

- Estado: aceptada
- Fecha: 2026-12-26

## Contexto

La ayuda promete que un clic en la fila de un servicio filtra las 2 páginas y otro clic lo quita. El wireframe
preveía las tablas en Deneb, como pide el [ADR 0025](0025-lo-que-filtra-va-en-deneb.md), pero la selección de un Deneb
solo filtra su página: cruzada con el segmentador Servicio, que sí llega a las 2, deja todo en cero.

## Decisión

- Las 2 tablas por servicio se dibujan en HTML Content.
- Sobre cada fila va un botón transparente que aplica un marcador del segmentador Servicio, sincronizado entre páginas.
  La medida `LA Marcador Salidas 1..10` o `LA Marcador Reemplazo 1..10` elige el marcador de cada botón: el del servicio
  de esa fila o, si ya está elegido, el que quita el filtro. Son 22 marcadores, 11 por página.
- En la página 1 el botón cubre las columnas de datos (676 px) y no la banda de la acción: con menos de 3 servicios en
  foco, un botón a todo el ancho filtraría al pulsar un espacio vacío. En la página 2 cubre la fila completa.
- La fila elegida se marca y las demás se atenúan (`ISFILTERED( Servicio )`).
- Con un solo servicio visible, como en una jefatura de la copia interna, la tabla muestra esa fila, sin subtítulo, sin
  la fila «Hospital» y sin marcas.
- La curva de permanencia sigue en Deneb, por su tooltip.

## Alternativas

- **Deneb con selección de fila.** Descartada: el filtro no llega a la otra página ni marca el segmentador.
- **Matriz nativa.** Descartada: no dibuja los puntos unidos ni las barras del diseño.
- **Drillthrough.** Descartada: cambia de página en lugar de poner y quitar un filtro.

## Consecuencias

- Las 2 tablas son una excepción al ADR 0025.
- El orden de los botones sigue al de su tabla: por foco en la página 1 y por `IdServicio` en la 2.
- Un servicio nuevo en `dim_servicio` pide sus 2 marcadores; `test_marcadores` falla hasta que existan.
