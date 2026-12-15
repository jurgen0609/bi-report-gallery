# Validación en el servicio: desercion-educacion

Prueba del reporte publicado, en la vista de lectura de Power BI y en el enlace público.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-15 |
| Commit publicado | `b8a519d` (PR 37), con el marcador de restablecer corregido; antes, `7126093` |
| Destino | Mi área de trabajo, informe `desercion-educacion` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 9,746 de 9,746 cifras |
| Guardas previas | CI de `main` en verde; capa `datos` del gate en GO, con la huella de predicciones sin cambio; capa `seguridad` en GO |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiMjc0M2JiY2UtZGIyOS00ODgxLWJkZDMtZDhmNjU5ZjU3ZjZlIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Pruebas funcionales

En la vista de lectura del servicio, con mouse real, el navegador en es-ES.

| Prueba | Resultado |
|---|---|
| Estado por defecto (133 alumnos a llamar, paneles cerrados, «Restablecer valores predeterminados» apagado) | Pasa |
| Los 5 segundos: el titular dice cuántos alumnos llamar y la lista muestra a quiénes, sin un clic | Pasa |
| Lista de 885 filas: el corte «Hasta aquí, las llamadas de esta semana» queda entre el puesto 133 y el 134, y el final llega al 885 | Pasa |
| Foto de Gestión: los 885 puntos siguen y solo 25 se encienden; la lista se filtra | Pasa |
| Ctrl+clic en «Estudios y pagos» conserva la foto: «14 de los 25 a llamar» | Pasa |
| Desplegables Carrera y Turno abiertos: panel oscuro y texto legible | Pasa |
| «Restablecer filtros»: vuelve al estado inicial, 0 píxeles de diferencia | Pasa |
| Riel a la página 2 y vuelta; la página 2 no cambia con los filtros de la 1 | Pasa |
| «¿Cómo leer?» y «Origen y cifras de control» en las 2 páginas: al cerrar, la página queda igual píxel a píxel | Pasa |
| El origen dice «138 de 138 cuadran con Python» | Pasa |
| Tooltips de los 4 gráficos Deneb que lo declaran (puntos, carreras, temas y cumplimiento) | Pasa |

## Enlace público

Abierto en Chrome con un perfil vacío, sin sesión: no pide cuenta. Cada comparación mide el lienzo píxel a píxel; los
estados filtrados sí difieren (de 124 mil a 200 mil píxeles), así que las pruebas miden algo.

| Prueba | es-ES | en-US |
|---|---|---|
| Estado por defecto, con la lista completa | Pasa | Pasa |
| Foto de Gestión y Ctrl+clic en «Estudios y pagos»: «14 de los 25 a llamar» | Pasa | Pasa |
| Foto, tema y Turno «nocturno», y luego «Restablecer filtros»: 0 píxeles | Pasa | Pasa |
| Carrera «Enfermería» y «Solo estudios», y luego «Todas las carreras»: 0 píxeles | Pasa | Pasa |
| Página 2 sin filtro, con la foto elegida en la 1 y tras restablecer: 0 píxeles las tres veces | Pasa | Pasa |
| «¿Cómo leer?» y «Origen y cifras de control» de las 2 páginas: abren y cierran con 0 píxeles | Pasa | Pasa |

Las cifras son iguales en los dos idiomas («4,424 filas», «44.37 %» y «138 de 138 cuadran con Python»): solo cambian
«Todas» y «All».

## Tiempos de carga

Carga en frío del enlace, por Chrome headless de 1920 x 1140, con la caché limpia desde `about:blank`. «Lista» es un
fotograma idéntico durante 2 segundos seguidos. El tope de la página 1 es de 15 s (decisión 6 del plan de R6).

| Medida | es-ES (s) | en-US (s) |
|---|---|---|
| Página 1, primera carga tras publicar | 27.3, 5.5 | 9.5, 11.2 |
| Página 2, primera carga tras publicar | 5.5, 7.4 | 5.5, 4.5 |
| Página 1, 4 cargas el mismo día | 6.8, 6.6, 5.5, 6.8 | 11.5, 5.5, 5.5, 7.2 |
| Página 1, 4 cargas, 10 minutos sin tráfico | 10.0, 6.5, 13.7, 6.5 | 8.5, 5.4, 6.0, 6.5 |
| Página 1, una carga al documentar | 8.5 | 7.5 |

**La primera carga de 27.3 s no es propia de este reporte.** De las 20 cargas de la página 1 medidas el día de la
publicación, 19 van de 5.4 a 13.7 s. Contra los otros informes públicos, medidos con el mismo método:

| Informe | es-ES (s) | en-US (s) | Peor |
|---|---|---|---|
| `desercion-educacion`, página 1 | 10.0, 6.5, 13.7, 6.5 | 8.5, 5.4, 6.0, 6.5 | 13.7 |
| `finanzas-banca` | 13.6, 6.5 | 7.4, 6.4 | 13.6 |
| `operaciones-mineria` | 10.8, 5.2 | 8.3, 5.6 | 10.8 |
| `comercial-banca` | 9.4, 8.3 | 28.0, 7.5 | 28.0 |
| Observatorio de servicio TI (P1) | 17.4, 6.5 | 14.3, 6.2 | 17.4 |

`comercial-banca`, publicado 3 días antes y sin una lista de 885 filas, también dio un pico de 28.0 s. La causa probable
es el servicio compartido; no se midió por dentro. Se decidió mantener el código y no contar ese pico como condición
de parada. Una carga aislada sobre 15 s se vuelve a medir antes de culpar al reporte.

## Corregido tras la primera prueba

La primera prueba, sobre `7126093`, encontró 1 defecto. Se corrigió y se volvió a publicar el mismo informe desde
`b8a519d`; las pruebas de arriba son las de esa versión.

| Observación | Corrección |
|---|---|
| «Restablecer filtros» abría a la vez «Origen y cifras de control» y «¿Cómo leer esta página?»: el marcador no declaraba los visuales de los paneles y el servicio los deja visibles | `RestablecerP1` declara los 10 visuales de overlay en `display.mode: hidden`; una prueba lo vigila ([ADR 0025](../../../docs/adr/0025-lo-que-filtra-va-en-deneb.md)) |
