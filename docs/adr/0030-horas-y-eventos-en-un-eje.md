# ADR 0030: las toneladas por hora y los eventos comparten un eje

- Estado: aceptada
- Fecha: 2026-12-24
- Tramo: V2 Operaciones, R8

## Contexto

La página 2 de V2 mostraba las toneladas por hora en un gráfico y los eventos del turno en una lista de texto debajo. Para
saber qué pasó en una hora baja, el lector tenía que cruzar los dos. En los 27 turnos hay 17 eventos por turno en promedio y
28 como máximo, de 8 causas: la lista no entra completa en el panel.

## Decisión

- **Un solo visual con un eje de 12 horas.** Arriba, un trazo por hora del plan al real; abajo, una fila por causa con sus
  eventos como barras. Con 8 causas las filas miden 42 px y con menos crecen hasta 58.
- **La brecha se escribe solo en las horas bajo el plan**, que van en el color de acento.
- **Un evento que detiene a más de 3 equipos lleva una franja** que cruza las dos partes. Los demás solo tienen su barra.
- **El texto dice «coincide».** El modelo no atribuye toneladas perdidas a un evento, y el reporte no lo afirma.
- **Un evento abierto llega hasta el corte.** Si es programado, un tramo gris sigue hasta su fin previsto. El fin real de un
  evento sin cerrar no se muestra, porque a esa hora no se conoce.
- **Se construye en Deneb, en un spec de Vega**, con una escala de tiempo común a los dos grupos de marcas.

## Alternativas

- **Dos visuales alineados a mano:** cada uno calcula su propio margen y el eje se corre al cambiar el ancho de un rótulo.
- **El Gantt nativo de Power BI:** resuelve la línea de tiempo, pero no comparte el eje con las toneladas por hora.
- **Mantener la lista de texto con desplazamiento:** en una sala de control nadie la desplaza.

## Consecuencias

- El spec de Vega reemplaza al de «Toneladas por hora» y a la lista de eventos en HTML Content.
- **Nota del 2026-12-25: qué es un evento abierto al corte.** Lo abierto de una misma causa que empezó en el mismo minuto
  es un solo evento, con una barra y un tooltip: a esa hora no se sabe cuál termina antes. Como todo evento abierto
  termina en la línea del corte, el rótulo va por fila y no por evento: dos con distinto inicio también lo anclaban ahí y
  se escribían uno sobre otro.
- El detalle de cada evento queda al pasar el mouse. Lo esencial (qué equipo, qué causa, si sigue en curso) va a la vista.
- La reconstrucción prueba el spec con el turno de más eventos, no solo con el de referencia.
