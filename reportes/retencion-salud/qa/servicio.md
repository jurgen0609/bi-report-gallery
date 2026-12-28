# Validación en el servicio: retencion-salud

Prueba del reporte publicado, por su enlace público.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-26 |
| Commit publicado | `ea8e3dc` (`main`, PR #62) |
| Publicación anterior | `be4ca2a` (`main`, PR #61), el mismo día y con el mismo enlace |
| Destino | Mi área de trabajo, informe `retencion-salud` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar», reemplazando el informe |
| Cuadre previo | 18,605 de 18,605 cifras |
| Guardas previas | Suite completa (`pase-a-prod`) en verde en el PR y CI de `main` en verde |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTY5ODdjYmEtNjFlNy00M2VmLThkMzAtMjM4ODMxOGIyOGUzIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Rótulos de la curva

El PR #62 solo cambia el gráfico de permanencia de la página 2: los rótulos de los 2 grupos se pisaban en 30 de las 75
combinaciones de filtros con 2 curvas. Se probó en el enlace público, en español y con mouse real, sobre `ea8e3dc`:

| Prueba | Resultado |
|---|---|
| Las 2 páginas al abrir | Pasa: 154 salidas; 71.6 vs 77.9 a los 12 meses |
| Grupo «Técnicos»: 75.4 y 74.1 a los 12 meses | Separados |
| Enero de 2025: 93.7 y 88.1 a los 3 meses, 80.3 y 80.5 a los 12 | Separados |
| «Restablecer filtros» vuelve al estado por defecto | Pasa: mismas cifras y filtros; 20 píxeles de suavizado, con 3 niveles de 255 como máximo |

En las 75 combinaciones, la posición se midió fuera del servicio, con el mismo spec y Vega en Node: 0 pisadas.

## Pruebas funcionales

En el enlace público, con Edge sin sesión (no pide cuenta) y mouse real. Las comparaciones son por píxeles sobre el
lienzo. Son de la publicación anterior (`be4ca2a`): lo que prueban no cambió en `ea8e3dc`.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto (154 salidas, paneles cerrados) | Pasa | Pasa, cifras idénticas |
| Listas de Año, Mes, Servicio y Grupo abiertas | Solo Grupo | Pasa las 4 |
| 2025, junio, Emergencia y Técnicos valen en las 2 páginas (7 salidas, 7 de 8 siguen) | No se probó | Pasa |
| Clic en la fila de Medicina filtra y otro clic vuelve al estado anterior, 0 píxeles | Pasa | No se probó |
| «¿Cómo leer?» de la página 1: cierra con «Cerrar» y con el velo, 0 píxeles | No se probó | Pasa |
| «¿Cómo leer?» de la página 2: cierra con «Cerrar», 0 píxeles | Pasa | No se probó |
| «Restablecer filtros» vuelve al estado por defecto | Pasa, 0 píxeles | Pasa |
| Después de restablecer, volver a elegir los 4 filtros da las mismas cifras | No se probó | Pasa |
| Segmentadores nativos | «Todas» | «All» |

En inglés, la comparación de la página 1 tras restablecer deja 2 píxeles de suavizado en las puntas de la marca del riel;
las cifras y los filtros son los del estado por defecto.

## Tiempos de carga

Carga en frío de la página 1 con Edge headless de 1920 x 1140 y la caché limpia, 4 cargas por idioma, el mismo día,
sobre `be4ca2a`. «Lista» es un fotograma idéntico durante 2 segundos seguidos. `finanzas-banca` sirve de control.
El tope es de 15 s.

| Informe | es-ES (s) | en-US (s) |
|---|---|---|
| `retencion-salud` | 9.5, 4.5, 6.4, 7.0 | 7.6, 5.5, 6.5, 5.5 |
| `finanzas-banca` (control) | 12.7, 7.5, 7.4, 6.6 | 7.6, 5.5, 6.5, 8.0 |

## Límite de la seguridad por servicio

El enlace público usa la copia sin seguridad. La seguridad por servicio se probó con 13 cuentas en Power BI Desktop, con
la copia interna ([`rls.json`](rls.json)). En el servicio no se puede repetir: las cuentas son de `example.com` y no
existen en el tenant.

## No probado en esta publicación

Pantallas táctiles o de teléfono, otro navegador distinto de Edge y el tiempo de carga de la página 2.
