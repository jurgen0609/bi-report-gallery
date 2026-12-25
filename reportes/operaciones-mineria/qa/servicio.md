# Validación en el servicio: operaciones-mineria

Prueba del reporte publicado, «Producción de mina, Cuprandes», en su enlace público.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-25, 17:23 |
| Commit publicado | `68bee96` (`main`); antes, `7f9f8b8` |
| Destino | Mi área de trabajo, reemplazando el informe `operaciones-mineria` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar», opción «Reemplazarlo» |
| Cuadre previo | 12,804 de 12,804 cifras |
| Guardas previas | lista negra en 0, gitleaks sin hallazgos en la historia y cuenta del Chrome del asiento igual a la de publicación |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Enlace público

Abierto en Edge sin sesión de Power BI (cero cookies de sesión de Microsoft): no pide cuenta y dibuja la página 1. La
página 2 se alcanza por el riel. Segundos desde la navegación hasta el último cambio de imagen, a 1920 x 1080, dos
cargas sin caché por caso, medidos sobre `7f9f8b8` (no se repitieron con `68bee96`, que no suma consultas ni visuales).

| Página | es-ES | en-US |
|---|---|---|
| Turno en curso | 11.8 y 6.6 | 10.9 y 7.1 |
| Desvío por equipo | 10.3 y 5.5 | 5.5 y 5.5 |

## Pruebas funcionales

Con el mouse real, en el enlace público.

### Rótulos de eventos abiertos y tramo gris (`68bee96`)

En «Toneladas por hora y eventos», sin cuenta y en es-ES.

| Corte | Qué se ve | Resultado |
|---|---|---|
| `29/09 B` 22:00 | Un solo rótulo, «C-02, C-05, C-16, en curso», y el tooltip de la barra nombra a los 3: «Sin operador, C-02, C-05, C-16: desde las 19:00, 180 min y sigue» | Pasa |
| `17/09 A` 11:00 | Las fallas abiertas se leen «4 equipos, en curso», sin franja | Pasa |
| `19/09 A` 08:00 | El tramo gris del mantenimiento de C-03 llega a las 15:00, el fin previsto | Pasa |

### Recorrido general (`7f9f8b8`)

| Prueba | es-ES | en-US |
|---|---|---|
| Página 1 abre en `30/09 A`, 14:00, sin cuenta | Pasa | Pasa |
| Selector: `29/09 B` 22:00 cambia chips, titular y cifras; la ✕ cierra sin perder la selección | Pasa | Pasa |
| El riel cambia de página y la selección se conserva | Pasa | Pasa |
| «Restablecer filtros» vuelve a `30/09 A`, 14:00, en las dos páginas | Pasa | No se repite |
| Tras restablecer, `28/09 A` sin hora se aplica y muestra las 14:00 | Pasa | No se repite |
| «¿Cómo leer?»: abre y cierra con «Cerrar» | Pasa: dos páginas | Pasa: página 2 |
| Tooltip de una hora en «Toneladas por hora y eventos» (08:00 a 09:00: 8,898 t vs 6,800 t de plan) | Pasa | No se repite |

Antes del pase, la vista de lectura del servicio se probó en es-ES y en en-US con una copia del mismo árbol: además de
lo anterior, los cortes de 08:00, 13:00, 14:00, 15:00, 17:00 y 19:00 y los tooltips de los eventos.

## Formato de las cifras

Toneladas enteras con coma de miles, porcentajes con un decimal como máximo y espacio antes de «%», minutos con un
decimal salvo los enteros, horas en 24 h y desvíos con «−» y «+». En en-US salen las mismas cifras y los mismos textos;
solo cambia el texto propio de Power BI («Pages», «94%»). El reporte no tiene visuales nativos con cifras: usa HTML
Content, Deneb, botones y segmentadores.

## Observaciones

| Observación | Efecto | Estado |
|---|---|---|
| Dos o más eventos abiertos de una misma causa dibujaban sus rótulos uno sobre otro en «Toneladas por hora y eventos» (`29/09 B` a las 22:00 se leía «C-0B, en curso»). Pasaba en 243 de los 324 cortes (la primera medición, 84, contaba solo los de igual hora de inicio). Además, el tramo gris de un programado abierto llegaba al fin real y no al previsto en 32 casos | El rótulo no se leía y el tramo adelantaba un fin que no se conocía | Corregido el 2026-12-25 en el prototipo, el modelo y el spec; en Desktop, 324 de 324 cortes iguales al prototipo y 0 rótulos pisados. Publicado el 2026-12-25 (`68bee96`) y probado en el enlace público |
| La lista del selector abre desplegada en la primera visita y contraída tras «Restablecer filtros» | La primera vez se ven las horas de cada turno | Se anota |
| La página 2 se alcanza también por enlace directo con `pageName` | Quien conozca el nombre de la página la abre sin pasar por el riel | Se anota: su contenido es parte de lo publicado |
