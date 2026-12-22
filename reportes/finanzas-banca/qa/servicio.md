# Validación en el servicio: finanzas-banca

Prueba del reporte publicado, en el enlace público y en la vista de lectura de Power BI.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-21 |
| Commit publicado | `20297b1`, con el rediseño visual (R8) |
| Antes | `b85eb2d` (2026-12-10), `becf030` (2026-12-08) y `e0ba563` |
| Destino | Mi área de trabajo, reemplazando el informe `finanzas-banca` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 3,336 de 3,336 cifras |
| Guardas previas | CI de `main` en verde; capas `seguridad` y `reporte` del gate en GO |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

El código de Publish to Web no cambió, y a los pocos minutos de publicar el enlace ya servía la versión nueva.

## Enlace público

Abierto con un perfil vacío, sin sesión: no pide cuenta y dibuja las dos páginas. Segundos desde la navegación hasta
el último cambio de imagen, a 1920 x 1080, en frío y con Chrome headless.

| Página | Idioma | Cargas | Mediana | Máxima |
|---|---|---|---|---|
| 01 Resultados vs plan | es-ES | 6 | 7.0 | 31.3 |
| 01 Resultados vs plan | en-US | 6 | 6.1 | 28.2 |
| 02 Estado de resultados y cartera | es-ES | 2 | 7.2 | 8.9 |
| 02 Estado de resultados y cartera | en-US | 2 | 5.7 | 6.2 |

La carga máxima de la página 1 es una sola en cada idioma; las otras cinco quedaron entre 4.7 y 7.2 segundos.

## Pruebas funcionales

Del 2026-12-21, en el enlace público, con mouse real y el navegador en es-PE
([ADR 0029](../../../docs/adr/0029-la-explicacion-sigue-al-medio.md)).

| Prueba | Resultado |
|---|---|
| Reversos de las lecturas A, B y C: se abren con el puntero y se cierran al salir | Pasa; en A, 0 píxeles de diferencia a los 10 s |
| Enlaces de setiembre: «Ver el detalle de Empresas» y «de Consumo» llegan a la página 2 con ese producto | Pasa |
| «Ver el estado de resultados» llega a la página 2 sin producto elegido | Pasa |
| Enero: el enlace de la lectura A cambia a Consumo y llega con Consumo y enero | Pasa |
| Foto de producto: un clic filtra la página 2 y otro quita el filtro; tooltip al pasar el puntero | Pasa |
| Mes en julio: cambian titular, cifras y gráficos, y se conserva al pasar de página por el riel | Pasa |
| «Restablecer filtros» vuelve a setiembre y al banco | Pasa |
| «¿Cómo leer?» en las dos páginas: 5 marcadores, «Cerrar» y filtros conservados | Pasa |
| Clics en zonas vacías: ningún visual pasa al frente (0 píxeles de diferencia) | Pasa |
| Sin pestañas ni paginador nativos: se navega con el riel | Pasa |

Con el navegador en en-US pasan la carga, el enlace a Empresas, «¿Cómo leer?» en la página 2 y «Restablecer filtros»,
con las mismas cifras y los mismos textos del reporte.

En la página 2, que está oculta, la barra inferior del visor muestra el rótulo «Páginas» (en en-US, «Pages»). No lista
páginas ni navega.

La lista de un segmentador queda abierta si el siguiente clic cae sobre un visual HTML; se cierra al pulsar de nuevo
el segmentador o cualquier botón.

## Formato de las cifras

Coma de miles, punto decimal y M para millones: un decimal bajo 100 (47.6) y ninguno desde 100 (1,238), igual con el
navegador en es-PE y en en-US.
