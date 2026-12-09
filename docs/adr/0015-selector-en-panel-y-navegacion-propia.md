# ADR 0015: el turno y la hora se eligen en un panel propio y la navegación es propia

- Estado: aceptada
- Fecha: 2026-12-09
- Tramo: V2 Operaciones, R5

## Contexto

El reporte de Operaciones se lee a un turno y a una hora de corte, que viven en la tabla desconectada `Corte`
([ADR 0013](0013-turno-y-corte-desconectados.md)). El wireframe firmado pedía dos selectores en el hueco de la
cabecera (x 1512, y 10, 360 x 64). R5 lo midió en Power BI Desktop y en el servicio el 2026-12-09:

- Con dos segmentadores sobre `Corte`, Power BI no limpia la selección que el otro deja fuera (limitación conocida de
  Fabric). Al pasar del turno A al B, la hora diría 14:00 con las cifras de las 02:00.
- Un segmentador desplegable con dos proyecciones (`NombreTurno` y `HoraCorte`) usa una sola `items.fontColor` para la
  caja cerrada y para la lista. Con texto visible, la caja dice «30/09 A (NombreTurno) + 14:00 (HoraCorte)», con el
  nombre técnico de las columnas. Con texto transparente, la caja se oculta, pero la lista abierta queda sin etiquetas.
- Un segmentador oculto pierde su `general.filter` cuando Desktop guarda, así que un estado inicial escrito ahí no
  sobrevive.
- Con una sola página visible, Power BI no dibuja pestañas ni el panel de páginas; con dos, las dibuja siempre.

## Decisión

- **Un solo selector «Turno ▸ hora», en un panel propio.** Segmentador nativo en modo lista, con `Corte[NombreTurno]` y
  `Corte[HoraCorte]` en `Values`, selección única, encabezado oculto, `sortDefinition` descendente por turno (30/09 A
  arriba) y `syncGroup` `Corte` en las 2 páginas. Los colores de la lista salen de medidas (`CO Tinta` sobre `CO Panel`).
  Vive en el grupo `GRP Selector`, junto a un velo sin relleno, el panel HTML (`HTML Panel Selector`) y el botón ✕,
  todos ocultos al abrir la página. Cuatro bookmarks (`SelectorAbrirP{n}` y `SelectorCerrarP{n}`) los muestran y los
  ocultan con `applyOnlyToTargetVisuals` y `suppressData`, para que la selección no cambie al abrir ni al cerrar.
- **La cabecera muestra el turno y el corte con medidas** (`HTML Turno y Corte`, con la hora en 44 px y una flecha ▾),
  nunca con el texto del segmentador. Un botón transparente del tamaño del hueco abre el panel.
- **Sin `general.filter`.** El estado inicial lo ponen las medidas de R4: sin selección, el turno es el de referencia
  (30/09 A) y la hora es la séptima (14:00 en el A, 02:00 en el B). Elegir solo un turno deja la hora en la séptima.
- **Navegación propia.** `p1turno` visible y `p2equipos` con `visibility: HiddenInViewMode`, así que Power BI no dibuja
  pestañas. Un botón transparente por pestaña, sobre el área de `zonas.json[].navegacion`, con la acción «Navegación de
  página».
- **Tecnología por bloque, confirmada** (extiende el [ADR 0010](0010-paginas-con-html-content-y-deneb-en-vega.md)):
  HTML Content, una medida por bloque, para el titular, las tarjetas, la barra, las listas, la tabla de equipos, los
  eventos y los dos overlays; Deneb escrito en Vega solo para «Toneladas por hora», con `autosize: fit` y separadores
  `es-PE`. Los overlays («¿Cómo leer?» y «Origen y cifras de control») abren y cierran por bookmark, con otros 8 bookmarks.

## Alternativas

- **Dos desplegables, uno de turno y otro de hora:** vuelve a la limitación de Fabric: la hora queda desfasada del turno
  sin que ningún visual lo avise.
- **Desplegable jerárquico con el texto transparente sobre el chip:** la `fontColor` es una sola y la lista abierta queda
  sin etiquetas. Tampoco sirve un desplegable plano.
- **Segmentador plano sobre una columna nueva de `Corte`** (por ejemplo «30/09 A, 14:00»): cambia la tabla de R4 y su
  cuadre, deja 324 opciones en una lista con scroll y ya no permite elegir solo el turno.
- **Caja del segmentador visible en el hueco:** muestra el texto técnico de las columnas y contradice la cabecera.
- **`general.filter` para fijar el estado inicial:** Desktop lo borra de un segmentador oculto al guardar.
- **Pestañas nativas de Power BI con las 2 páginas visibles:** no se integran a la cabecera con el monograma, el título y
  la pestaña activa marcada que dibuja el chrome del nivel.

## Consecuencias

El selector no se prueba con el linter: cada cambio del grupo `GRP Selector` o de sus bookmarks exige abrir el panel
en el servicio y comprobar que abrirlo y cerrarlo conserva el turno y la hora, que la página 2 hereda la selección y
que sin selección vuelve a 30/09 A a las 14:00. Tras un Ctrl+S en Desktop, el estado por defecto puede derivar (un
`isHidden` o un `general.filter` nuevo), y `construir.py` lo regenera. La lista sale expandida, con todos los turnos y
sus horas, y las horas del turno elegido solo se atenúan: es el comportamiento del segmentador jerárquico en modo lista.
La navegación depende de `HiddenInViewMode`: Publish to Web se comprueba en R6.

## Excepciones del BPA

Las medidas de R5 pasan el BPA de Tabular Editor con cuatro excepciones, declaradas por la anotación
`BestPracticeAnalyzer_IgnoreRules` de cada medida (decisión 7 del plan de R5). Cada una tiene su motivo.

| Medida | Regla | Motivo |
|---|---|---|
| `HTML Tabla Equipos` | `USE_THE_DIVIDE_FUNCTION_FOR_DIVISION` | El denominador `_DesvioTope` sale de `MAX( 1, ... )`: nunca es 0. |
| `HTML Tabla Equipos` | `AVOID_USING_'1-(X/Y)'_SYNTAX` | No es un complemento de porcentaje: es la coordenada vertical de una barra SVG, `18 - 2 - DIVIDE(...) * 14`. |
| `DN Hora Corte` | `MEASURES_SHOULD_NOT_BE_DIRECT_REFERENCES_OF_OTHER_MEASURES` | Expone `PA Hora` con el prefijo `DN` al conjunto de datos de Deneb, que solo lee medidas de su rol. |
| `CO Cabecera` | `UNNECESSARY_MEASURES` | El SVG del chrome lee el token por su rol: el rol completo se mantiene aunque la medida no tenga otro consumidor. |
