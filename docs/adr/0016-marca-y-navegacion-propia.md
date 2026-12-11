# ADR 0016: todo reporte lleva marca y navegación propia

- Estado: aceptada
- Fecha: 2026-12-10
- Tramo: V1 Finanzas, reajuste

## Contexto

V2 Operaciones abre con un monograma en la cabecera, pestañas propias y la navegación nativa de Power BI apagada
([ADR 0015](0015-selector-en-panel-y-navegacion-propia.md)). V1 Finanzas es anterior: su cabecera solo tenía título y
subtítulo, y sus 2 páginas estaban visibles, así que el enlace público mostraba las pestañas nativas de Power BI.

## Decisión

Todo reporte de la vitrina con más de una página:

- Lleva un monograma de su empresa ficticia en la cabecera, junto al título del reporte, y el mismo subtítulo en todas
  las páginas.
- Dibuja sus pestañas en el chrome del nivel (layout-toolkit 1.6.0). Solo la primera página queda visible y las demás
  llevan `visibility: HiddenInViewMode`.
- Pone un botón transparente `PageNavigation` sobre cada pestaña de `zonas.json[].navegacion`. El de la pestaña propia
  es opcional: la página ya está abierta.
- En el nivel estratégico, la marca de la pestaña activa va en `cabeceraSuave`: `accion` da 2.31:1 sobre la cabecera.

En V1 Finanzas la cabecera sigue en una línea de 72 px y la grilla de contenido no se mueve. La segunda pestaña,
«Estado y cartera», termina en x 1144.9 y el límite es 1229.3. El nombre de la página no cambia.

Las tarjetas ya cumplían la regla de no sobredimensionar y no cambian: miden 345.6 x 216 px (el 20 % del alto del
lienzo) y la cifra va en 64 px.

## Alternativas

- **Pestañas nativas con las 2 páginas visibles:** no se integran a la cabecera.
- **Cabecera de dos líneas, como la del nivel operativo:** obliga a bajar todo el contenido de las 2 páginas.
- **Marca activa en `accion`:** no llega al mínimo de 3:1 para un elemento gráfico.
- **Pestaña «Estado de resultados y cartera»:** llegaría a x 1250.1 y pasa el límite.

## Consecuencias

- [`test_navegacion.py`](../../pruebas/unitarias/test_navegacion.py) exige en cada reporte de varias páginas una sola
  página visible y, en cada una, un botón sobre cada pestaña de las otras, a 1 px de `zonas.json`.
- Un texto de cabecera más largo o una página nueva obligan a regenerar el chrome y los botones.
- La navegación depende de `HiddenInViewMode`: se comprueba en el servicio después de cada publicación.
