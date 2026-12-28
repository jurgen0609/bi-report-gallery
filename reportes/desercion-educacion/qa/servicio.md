# Validación en el servicio: desercion-educacion

Prueba del reporte publicado, por su enlace público.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-23 |
| Commit publicado | `69f2f2a` (`main`, PR #49, mejoras de las 2 páginas); antes, `b8a519d` |
| Destino | Mi área de trabajo, informe `desercion-educacion`, reemplazado con el mismo nombre |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 9,746 de 9,746 cifras |
| Guardas previas | Suite completa (`pase-a-prod`) en verde en el PR y CI de `main` en verde |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

Reemplazar el informe conservó el código de Publish to Web: el mismo enlace sirve el diseño nuevo.

## Pruebas funcionales

En el enlace público, con Chrome sin sesión (no pide cuenta) y mouse real. Las comparaciones son por píxeles sobre el
lienzo.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto (133 alumnos por llamar, paneles cerrados) | Pasa | Pasa, cifras idénticas |
| Foto de Gestión y Ctrl+clic en «Estudios y pagos»: «14 de los 25 por llamar» | Pasa | Pasa |
| Sobre esa selección, Turno «nocturno» y luego «Restablecer filtros»: 0 píxeles de diferencia | Pasa | Pasa |
| Carrera «Enfermería» y «Solo estudios», y luego la foto de todas las carreras: 0 píxeles | Pasa | Pasa |
| Página 2 sin filtro, con la foto elegida en la 1 y tras restablecer: 0 píxeles | Pasa | Pasa |
| «¿Cómo leer?», con 4 marcadores en la página 1 y 5 en la 2: cierra con 0 píxeles | Pasa, con «Cerrar» y con el velo en las 2 | Pasa, con «Cerrar» en la 2 y con el velo en la 1 |
| Tooltips de puntos, carreras, temas y riesgo estimado vs abandono real | Pasa | No se probó |
| Segmentadores nativos | «Todas» | «All» |

La página 2 y su ayuda son idénticas píxel a píxel en los dos idiomas.

La misma versión del PBIP se probó antes en la vista de lectura, como informe de prueba. Ahí se vio además que el corte
«Hasta aquí, las llamadas de esta semana» queda entre el puesto 133 y el 134 y que la lista termina en el 885; que un
clic simple en un tema suelta la foto elegida (D57); que otra foto la reemplaza, y que otro clic o la foto de todas la
limpian.

## Tiempos de carga

Carga en frío de la página 1 con Chrome headless de 1920 x 1140 y la caché limpia, 4 cargas por idioma, el mismo día.
«Lista» es un fotograma idéntico durante 2 segundos seguidos. `finanzas-banca` sirve de control. El tope es de 15 s.

| Informe | es-ES (s) | en-US (s) |
|---|---|---|
| `desercion-educacion` | 6.8, 6.6, 4.9, 4.1 | 6.4, 4.3, 4.1, 5.1 |
| `finanzas-banca` (control) | 8.4, 7.1, 6.4, 4.5 | 5.5, 5.0, 5.9, 11.0 |

## Observación abierta

En el filtro Turno, de 120 px, la opción «Seleccionar todo» sale cortada. La versión anterior también la tenía así.

## No probado en esta publicación

Pantallas táctiles o de teléfono, otro navegador distinto de Chrome y el tiempo de carga de la página 2.
