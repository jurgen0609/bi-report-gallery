# Validación en el servicio: comercial-banca

Prueba del reporte publicado, en la vista de lectura de Power BI.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-12 |
| Commit publicado | `ed7846b`, con las 3 correcciones de la primera prueba; antes, `9029cec` |
| Destino | Mi área de trabajo, informe `comercial-banca` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 23,217 de 23,217 cifras |
| Guardas previas | CI de `main` en verde; capa `seguridad` del gate en GO |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiY2VkNGE0NGEtYjUwYy00YzQ5LTgwMGMtM2YwZTJmZGZmMmQwIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Pruebas funcionales

En la vista de lectura del servicio, con mouse real, el navegador en es-ES y en en-US.

| Prueba | Resultado |
|---|---|
| Estado por defecto (S39, toda la red, paneles cerrados) | Pasa |
| Chips Semana, Zona, Producto y Agencia con sus paneles | Pasa |
| La selección se hereda a la página 2 | Pasa |
| Segundo clic sobre la agencia elegida: la quita | Pasa |
| «¿Cómo leer?» y «Origen y cifras de control» en las 2 páginas: al cerrar, la página queda igual píxel a píxel | Pasa |
| Clics en zonas vacías: ningún visual pasa al frente | Pasa |
| «Restablecer valores predeterminados»: vuelve al estado inicial | Pasa |
| Tooltips de ranking, embudo, producto, tendencia y colocaciones | Pasa |

## Enlace público

Abierto en Chrome con un perfil vacío, sin sesión: no pide cuenta.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto | Pasa | Pasa |
| Tooltip del ranking | Pasa | Pasa |
| Pestañas propias | Pasa | Pasa |
| Chip Zona, con su herencia a la página 2 | Pasa | No se probó |
| Panel «¿Cómo leer?» | Pasa | No se probó |

## Corregido tras la primera publicación

La primera prueba, sobre `9029cec`, encontró 3 defectos. Se corrigieron, se volvió a publicar el mismo informe desde
`ed7846b` y las 3 pruebas pasaron.

| Observación | Corrección |
|---|---|
| Los tooltips de ejecutivos no aparecían: el gráfico de colocaciones, vacío en ese modo, quedaba encima | Ejecutivos queda encima y colocaciones deja su tooltip, que repetía la tabla |
| El tooltip del ranking rotulaba con nombres internos | Rotula «Zona» o «Agencia» y el avance de la semana o del mes |
| Tras «Ver sus ejecutivos», al volver por la pestaña el panel Agencia seguía abierto | La pestaña de la página 2 cierra el panel |
