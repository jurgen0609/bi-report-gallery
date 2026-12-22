# ADR 0027: un reporte puede ir sobre un solo plano y con el riel compacto

- Estado: aceptada
- Fecha: 2026-12-14
- Tramo: Rediseño visual, V4 R3b

## Contexto

El sistema iguala el oficio y cada reporte tiene su propio diseño. Con un solo riel (ancho, con los filtros apilados) y
dos superficies que dibujan tarjetas (`flotante` y `luz`), el primer prototipo de Deserción salió con la misma silueta
que Comercial en otro color: riel de 248 px, fila de tarjetas con foto y paneles redondeados con barras.

## Decisión

- `estilo.json` suma dos valores a la dirección de arte:
  - `superficie: "plana"`: los visuales van sobre el lienzo, sin fondo, borde ni sombra. Separan el aire y una línea.
  - `riel: "compacto"`: marca y páginas numeradas en 88 px, y los filtros en una fila bajo el titular. Sin la clave, el
    riel es el ancho.
  - `riel: "iconos"` (2026-12-21): el compacto con un ícono y su nombre por página, y la cabecera con el nombre de la
    página, el del reporte debajo, un filete y el titular.
  - `riel: "ancho-iconos"` (2026-12-21): el ancho, que conserva los filtros, con esos mismos íconos y cabecera. El contexto
    va bajo el titular porque no hay una fila de filtros a su lado.
- Con el riel compacto, la página activa y los botones van en `tinta`: el color de la marca queda para los datos. Con
  íconos, la página activa va en `accion`, con una barra de `tinta` contra el borde: se reconoce de un vistazo.
- El contenedor explícito del ADR 0026 se sigue generando; en la superficie plana sale con `show` en `false`. Un overlay
  pinta su propio fondo dentro del visual.
- Se conserva el marco común: marca, páginas numeradas con la activa llena, «Restablecer filtros» y «¿Cómo leer?» arriba
  a la derecha y el número de página al centro.

## Alternativas

- Cambiar solo la paleta: el esqueleto seguía siendo el mismo.
- Dibujar el marco de Deserción a mano: se pierde la fuente única y la medición del texto.
- Un riel de íconos sin texto: no muestra el nombre de la página.

## Consecuencias

El marco necesita la versión de `layout-toolkit` que trae `geometria.rielCompacto`; `riel: "ancho-iconos"` pide la 1.11.0. Los marcos de los demás
reportes no cambian. Las pruebas están en `pruebas/unitarias/test_generar_derivados.py` y `test_componer_tokens.py`.
