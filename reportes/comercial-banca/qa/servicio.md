# Validación en el servicio: comercial-banca

Prueba del reporte publicado, por su enlace público.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-22 |
| Commit publicado | `661fe89` (`main`, PR #47, mejoras de las 2 páginas); antes, `7d7a36f` |
| Destino | Mi área de trabajo, informe `comercial-banca`, reemplazado con el mismo nombre |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 37,820 de 37,820 cifras |
| Guardas previas | Suite completa (`pase-a-prod`) en verde en el PR y CI de `main` en verde |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

Reemplazar el informe conservó el código de Publish to Web: el mismo enlace sirve el diseño nuevo.

## Pruebas funcionales

En el enlace público, con Chrome en un perfil vacío y sin sesión (no pide cuenta), mouse real. Las comparaciones son por
píxeles sobre el lienzo.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto (2026, setiembre, toda la red, overlays cerrados) | Pasa | Pasa, cifras idénticas |
| Foto de MYPE: filtra la página (97.8 % de su meta, 7,176 solicitudes) | Pasa | Pasa, cifras idénticas |
| «Restablecer filtros» tras la foto: vuelve al estado inicial | Pasa, 0 píxeles de diferencia | Pasa, 0 píxeles de diferencia |
| «¿Cómo leer?» en la página 1: abre con 6 marcadores y cierra | Pasa, 0 píxeles de diferencia | No se probó |
| Página 2 por el riel de páginas | Pasa | No se probó |
| Selector de producto en la tendencia: cambia el gráfico y el titular | Pasa | No se probó |
| «¿Cómo leer?» en la página 2: abre con 4 marcadores y cierra | Pasa, 0 píxeles de diferencia | No se probó |
| Año 2025 en las 2 páginas: sin meta ni año pasado, sin mensajes de error | Pasa | No se probó |
| Zona Lima Centro: la página 1 pasa a sus agencias | Pasa | No se probó |
| Segmentadores nativos | «Todas» | «All» |

La misma versión del PBIP se probó antes en la vista de lectura, como informe de prueba: Año, Mes y Zona viajan entre
páginas, y con una agencia la página 2 muestra a sus ejecutivos.

## Selección al recargar

| Caso | Resultado |
|---|---|
| Recargar la misma pestaña con una zona elegida | Conserva Año y Zona |
| Cerrar el navegador y volver a abrir el enlace | Estado inicial, 0 píxeles de diferencia |
| «Restablecer filtros» y recargar | Estado inicial, 0 píxeles de diferencia |

`finanzas-banca`, publicado con los mismos ajustes de reporte, no conserva la selección al recargar. La causa de la diferencia
no se determinó.

## Tiempos de carga

Carga en frío de la página 1 con Chrome headless, 4 cargas por idioma, el mismo día. `finanzas-banca` sirve de control.

| Informe | es-ES | en-US |
|---|---|---|
| `comercial-banca` | 5.4 a 5.9 s, y una de 26.9 s | 4.6 a 7.4 s |
| `finanzas-banca` (control) | 8.9 a 18.5 s | 6.5 a 15.0 s |

## No probado en esta publicación

Tooltips, pantallas táctiles o de teléfono, y otro navegador distinto de Chrome.
