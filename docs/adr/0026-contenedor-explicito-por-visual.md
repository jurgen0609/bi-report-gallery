# ADR 0026: el contenedor de cada visual va explícito y se genera desde los tokens

- Estado: aceptada
- Fecha: 2026-12-14
- Tramo: Rediseño visual, V4 R3b

## Contexto

El tema declara el fondo, el borde con su radio y la sombra en `visualStyles."*"."*"`. Power BI Desktop dibuja ese
comodín. El servicio no, ni en la vista de lectura ni en Publish to Web: un KPI o una tarjeta que no declara su
contenedor sale plano y sin fondo. Se midió el 2026-12-14 con un informe de prueba. En el mismo informe, los visuales
con `background`, `border` y `dropShadow` en su `visualContainerObjects` sí se dibujaron bien. Las 3 `cero-<nivel>`
dependían del comodín en sus 2 KPI.

## Decisión

- `herramientas/generar_derivados.py` escribe el contenedor en cada `visual.json` de un reporte rediseñado, con los
  valores de sus tokens. La función `armar_superficie` da los mismos valores al tema y al contenedor.
- **Qué visual es una superficie:** todos, salvo los que declaran `background.show` en `false` (botones, slicers,
  overlays y piezas que van sobre otra). No hay marcas ni listas a mano.
- Un color va como literal, que es lo que se probó en el servicio. No es un hex a mano: sale del token y cambia con él.
- El archivo no se reescribe si su contenedor ya coincide, aunque Desktop lo haya guardado con otro formato.
- El comodín del tema se queda: sirve a un visual nuevo mientras se construye en Desktop.

## Alternativas

- Plantilla de patrón que cada visual copia: se copia una vez y después diverge de los tokens sin aviso.
- Color por campo, desde las medidas `CO *`: no se probó en un contenedor, y el radio y la sombra serían literales igual.
- Sombra y panel dibujados en el SVG de fondo: no siguen al visual cuando se mueve o se oculta por un marcador.

## Consecuencias

La capa `diseno` del gate compara estos archivos como los demás derivados: un visual sin su contenedor, o con el de otra
marca, da NO-GO. Después de agregar o guardar un visual se corre `python -m herramientas.generar_derivados`. Una pieza
transparente tiene que declarar su fondo apagado, o recibe el panel. Las pruebas están en
`pruebas/unitarias/test_generar_derivados.py`.
