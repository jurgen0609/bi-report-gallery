# Validación en el servicio: comercial-banca

Prueba del reporte publicado, en la vista de lectura de Power BI.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-20 |
| Commit publicado | `7d7a36f` (`main`, PR #41, diseño de Plenabank); antes, `ed7846b` |
| Destino | Mi área de trabajo, informe `comercial-banca`, reemplazado con el mismo nombre |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 36,860 de 36,860 cifras |
| Guardas previas | CI de `main` en verde con `pase-a-prod`; capa `seguridad` del gate en GO |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

Reemplazar el informe conservó el código de Publish to Web: el mismo enlace sirve el diseño nuevo.

## Pruebas funcionales

En la vista de lectura del servicio, con mouse real, navegador en es-ES. Las comparaciones son por píxeles sobre el lienzo.

| Prueba | Resultado |
|---|---|
| Estado por defecto (2026, setiembre, toda la red, overlays cerrados) | Pasa |
| Foto de MYPE: filtra la página (97.8 % de su meta, 7,176 solicitudes) | Pasa |
| «Restablecer filtros» tras la foto: vuelve al estado inicial | Pasa, 0 píxeles de diferencia |
| «¿Cómo leer?»: abre con 5 marcadores y cierra | Pasa, 0 píxeles de diferencia |
| «Origen y cifras de control»: abre (91 de 91 cifras cuadran) y cierra | Pasa, 0 píxeles de diferencia |
| Página 2 por el riel de páginas | Pasa |

## Enlace público

Abierto en Chrome con un perfil vacío, sin sesión: no pide cuenta.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto | Pasa | Pasa, cifras idénticas |
| Foto de MYPE y «Restablecer filtros» | Pasa, 0 píxeles | No se probó |
| Segmentadores nativos | «Todas» | «All» |

## No probado en esta publicación

Año, Mes y Zona hacia la página 2, tooltips y tiempos de carga en frío del enlace.

## Corregido en la publicación anterior (2026-12-12)

La primera prueba de `9029cec` encontró 3 defectos en un diseño que ya no existe (chips, paneles y ranking). Se corrigieron en
`ed7846b` y quedan como historia en el repo.
