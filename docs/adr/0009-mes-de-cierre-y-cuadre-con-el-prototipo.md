# ADR 0009: el mes de cierre es una tabla desconectada y el modelo se cuadra contra el prototipo

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V1 Finanzas, R4

## Contexto

El reporte de Finanzas se lee «al cierre de un mes»: acumulado de enero a ese mes, saldo de ese fin de mes y, a la
vez, series del año completo con plan y forecast. Un filtro sobre el calendario recortaría esas series. Además, las
24 cifras del manifiesto son totales de setiembre: no cubren las series mensuales, las líneas del estado de
resultados ni la mora por producto que el wireframe muestra.

## Decisión

- **Mes de cierre desconectado.** La tabla `MesCierre` (en M, sin relaciones) lista los meses con resultado real del
  año de corte. Las medidas leen la selección y, sin ella, usan el último. Con un cierre anterior al último, las
  medidas de forecast quedan vacías: el forecast guardado es el del corte.
- **Solo lo que el reporte usa.** El modelo carga calendario, producto, rubro, escenario y los cinco hechos, sin las
  columnas que ninguna medida o visual lee. Agencia, segmento y ejecutivo llegan con el reporte que los necesite.
- **Porcentajes como fracción** en el modelo, con formato de porcentaje. La consulta del cuadre los multiplica
  por 100.
- **Cuadre contra el prototipo.** `qa/cuadre.json` admite una sección `prototipo`: cada celda de `datos.json` es una
  cifra esperada, a 4 decimales, y una celda vacía exige que el modelo también la deje vacía. La capa
  `cuadre_modelo` la exige junto con las cifras del manifiesto.

## Alternativas

- Segmentador sobre el calendario: obliga a deshacer el filtro en cada serie anual y un visual que lo olvide queda
  recortado sin error.
- Cargar todo el gold: columnas y tablas sin uso, que el BPA marca y que habría que mantener sin nada que las pruebe.
- Cuadrar solo el manifiesto: una medida de serie o de línea podría estar mal con la capa en verde.

## Consecuencias

Un cambio del prototipo o de sus datos vuelve a exigir la medición del modelo. Una consulta nueva en `datos.json`
sin clave declarada falla en el gate, así que no queda sin comparar. La comparación a 4 decimales mezcla sumas en
decimal del prototipo con coma flotante del motor: una diferencia en el último decimal se revisa caso por caso.
La revisión del último decimal la reemplaza el [ADR 0014](0014-redondeo-del-cuadre.md).
