# ADR 0021: La agencia y la zona de Comercial se eligen en sus chips, sin drill-through

- Estado: aceptada
- Fecha: 2026-12-11
- Tramo: V3 Comercial, R5

## Contexto

La spec de Comercial pedía un drill-through de la agencia a la página 2 (D10), y la prueba 4 del paso 0
([ADR 0017](0017-un-modelo-por-reporte.md)) mostró que el drill-through funciona en el enlace público. Al construir
las páginas aparecen tres límites. Son comportamiento conocido de la plataforma y no se midieron en este repo:

- En un visual Deneb, el clic izquierdo no ejecuta un drill-through: solo lo ofrece el menú contextual, con clic
  derecho.
- Un drill-through y un segmentador sobre la misma columna se intersectan en la página de destino: llegar con una
  agencia y elegir otra en el chip deja la página vacía.
- Un visual no se filtra a sí mismo: un clic en una zona del ranking no cambia las filas de ese ranking ni el valor
  del chip Zona.

## Decisión

- **Cuatro chips con panel propio** (Semana, Zona, Producto y Agencia), con el patrón del
  [ADR 0015](0015-selector-en-panel-y-navegacion-propia.md): el valor de la cabecera lo escribe una medida con una
  flecha ▾, un botón transparente abre el panel, y la lista es un segmentador en modo lista, de selección única, con
  `syncGroup` en las 2 páginas y sin `general.filter`. Los 16 bookmarks de abrir y cerrar usan
  `applyOnlyToTargetVisuals` y `suppressData`.
- **La agencia no tiene drill-through.** En `p1metas`, el segmentador de agencia lleva la interacción `NoFilter` hacia
  todos los visuales salvo su chip y el ranking. Las medidas del ranking leen la agencia elegida, la marcan y quitan
  su filtro para listar las demás.
- **«Ver sus ejecutivos ▸»** (panel de agencia de la página 1) navega a `p2tendencia`; la selección viaja por el
  `syncGroup`.
- **La lista de agencias sigue a la zona** con la medida `FI Agencia En Zona` como filtro del segmentador.
- **La zona se elige solo en el chip.** El ranking va sin `enableSelection` y sus subtítulos dicen dónde elegir.
- **Navegación propia** ([ADR 0016](0016-marca-y-navegacion-propia.md)): `p2tendencia` en `HiddenInViewMode` y un
  botón transparente sobre cada pestaña.
- **Tecnología por bloque** ([ADR 0010](0010-paginas-con-html-content-y-deneb-en-vega.md)): HTML Content para las
  tarjetas, los titulares, las tasas del embudo, el tiempo de respuesta, los chips, el pie y los overlays; Deneb en
  Vega para el ranking, las barras del embudo, el avance por producto, las 13 semanas y, en el mismo lugar, los
  ejecutivos y las colocaciones, cada spec vacío fuera de su modo.
- **El de ejecutivos va encima.** El visual de arriba se queda con el puntero aun vacío, así que solo ese muestra
  tooltip. El de colocaciones no declara ninguno: su avance y el rango de sus agencias ya son columnas de la tabla.
- **La pestaña «Metas de la semana» de la página 2 aplica el bookmark que cierra el panel de agencia de la
  página 1**, que cambia de página: «Ver sus ejecutivos» sale de ella con el panel abierto.

Reemplaza a D10 de la spec y, solo en el paso del ranking al detalle, a la consecuencia del ADR 0017.

## Alternativas

- **Drill-through desde el ranking, con clic derecho:** la acción queda escondida en un menú contextual, y quien abre
  el enlace público no la busca.
- **Los dos caminos, chip y drill-through:** son dos estados de agencia sobre la misma columna, que se intersectan en
  la página 2.
- **Clic en la zona del ranking como filtro:** el ranking no cambiaría y el chip no se enteraría de la zona.
- **Segmentador nativo desplegable en la cabecera:** descartado en el ADR 0015 (una sola `fontColor` para la caja y la
  lista).
- **Un solo spec con ejecutivos y colocaciones:** recupera los dos tooltips, pero el visual tiene un único conjunto
  de filas, por ejecutivo en un modo y por zona en el otro, y obliga a reescribir las medidas de ambos.

## Consecuencias

Los paneles no se prueban con el linter ni con el Desktop Bridge: cada cambio de un grupo de panel o de sus bookmarks
exige abrirlo en el servicio y comprobar que conserva la selección, que la otra página la hereda, que un segundo clic
en la fila marcada vuelve al defecto y que la agencia elegida no cambia las cifras de la página 1. Un visual nuevo en
`p1metas` tiene que entrar en las interacciones `NoFilter` de la agencia; `construir.py` las arma desde la lista de
visuales. La navegación se comprueba en el servicio después de cada publicación.

## Excepciones del BPA

Las medidas de R5 declaran sus excepciones con la anotación `BestPracticeAnalyzer_IgnoreRules`.

| Medidas | Regla | Motivo |
|---|---|---|
| Las de texto (colores, locale, HTML y textos de los specs) | `INTEGER_FORMATTING`, `PROVIDE_FORMAT_STRING_FOR_MEASURES` | El BPA toma como entera toda medida sin formato, y un texto no lo lleva. |
| `CO Panel`, `CO Accion`, `CO Sobre Accion`, `CO Barra Real`, `CO Cabecera Texto` | `AVOID_DUPLICATE_MEASURES` | Dos roles del token con el mismo valor siguen siendo dos roles. |
