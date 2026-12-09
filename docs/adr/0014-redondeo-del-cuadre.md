# ADR 0014: lo que da el modelo se redondea por el mismo camino que la celda del prototipo

- Estado: aceptada
- Fecha: 2026-12-08
- Tramo: V2 Operaciones, R4

## Contexto

Una celda numérica de `datos.json` se redondea dos veces antes de compararse: al extraerla queda con 6 decimales
(`round` de Python sobre el double de DuckDB) y el cuadre la lleva a 4 con `ROUND_HALF_UP`. Lo que da el modelo
iba directo a 4. En R4 de Operaciones, 8 de las 12,804 cifras fallaban en el 4.º decimal sin error en el DAX:

- dos mitades exactas, donde el double del motor queda apenas por debajo (`37.80624999999999` contra `37.8063`);
- seis dobles redondeos, donde el 6.º decimal empuja el 4.º (`-5.548449612403101` contra `-5.5485`).

Con 12,804 cifras y un gate automático, no se puede revisar a mano cada diferencia en el último decimal, como
pedía el ADR 0009.

## Decisión

- Una cifra que viene de un `datos.json` (secciones `prototipo` y `turnos` de `qa/cuadre.json`) lleva
  `decimales_origen`. Lo que da el modelo pasa primero por `normalizar_numero`, la misma función con la que
  `extraer_prototipo` guarda la celda, y después por el redondeo a 4 decimales de siempre.
- Las cifras del manifiesto no pasan por esa función: el generador las fija con sus propios `decimales` y no tienen
  un redondeo intermedio.
- La comparación sigue siendo exacta a 4 decimales: no hay tolerancia.

Medido el 2026-12-08 con la medición del motor: Operaciones pasa de 8 a 0 fallas en 12,804 cifras, y Finanzas
(278) y los tres PBIP cero (2 cada uno) siguen sin fallas.

## Alternativas

- Redondear lo obtenido a 6 decimales con `ROUND_HALF_UP` en todas las cifras: también da 0 fallas, pero aplica a
  lo obtenido un redondeo distinto del que tuvo lo esperado, y también al manifiesto, que no lo tuvo.
- Guardar más decimales en `datos.json`: no corrige las dos mitades exactas y reescribe los `datos.json` ya
  aprobados.
- Una tolerancia (por ejemplo, 0.0001): aceptaría un error real en el último decimal.

## Consecuencias

La frase «una diferencia en el último decimal se revisa caso por caso» del ADR 0009 queda reemplazada por esta
regla. `normalizar_numero` vive en `herramientas/cuadre_modelo.py` y la importa `extraer_prototipo`, así la
extracción y el cuadre no pueden usar redondeos distintos. Una consulta nueva en un `datos.json` hereda la regla
sin configuración. Si cambia el número de decimales de la extracción, cambian los `datos.json` y hay que volver a
medir el modelo.
