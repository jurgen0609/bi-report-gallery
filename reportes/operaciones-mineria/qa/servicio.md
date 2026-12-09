# Validación en el servicio: operaciones-mineria

Prueba del reporte publicado, en la vista de lectura de Power BI.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-09 |
| Commit publicado | `dd449d1` (`main`) |
| Destino | Mi área de trabajo, reemplazando el informe `operaciones-mineria` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 12,804 de 12,804 cifras |
| Guardas previas | lista negra en 0, gitleaks limpio y cuenta del Chrome del asiento igual a la de publicación |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZTBkYWU3MGEtZGIzOS00NjQ3LWFlZmUtODA0MzNlMzgzNjVhIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Enlace público

Abierto en Chrome con un perfil vacío, sin sesión: no pide cuenta y dibuja la página 1. La página 2 se alcanza por su
botón de pestaña y la barra de Publish to Web no la lista como página suelta. Segundos desde la navegación hasta el
último cambio de imagen, a 1920 x 1080, dos cargas en frío por caso (sin caché, desde una página en blanco).

| Página | es-ES | en-US |
|---|---|---|
| 01 Turno en curso | 7.2 y 7.7 | 6.8 y 3.9 |
| 02 Equipos por desvío | 5.6 y 5.4 | 6.0 y 3.3 |

## Pruebas funcionales

En la vista de lectura del servicio («Mi área») con el navegador en es-ES, tras «Restablecer valores
predeterminados».

| Prueba | Página 1 | Página 2 |
|---|---|---|
| Estado por defecto (30/09 A, 14:00, paneles cerrados, sin pestañas ni panel de páginas de Power BI) | Pasa | Pasa |
| Selector: abre con el chip; `29/09 B` 22:00 cambia chip, pie y cifras; ✕ y clic fuera cierran sin perder la selección; `28/09 A` deja solo 14:00; quitar la selección vuelve a 30/09 A 14:00 | Pasa | Pasa |
| Cortes de 30/09 A a las 08:00, 13:00, 14:00, 17:00 y 19:00: titular, «Qué hacer ahora» y titular de la página 2 con el literal del wireframe | Pasa: 3 estados del titular, lista vacía a las 08:00 y 13:00, 4 filas a las 14:00 | Pasa: titular a las 13:00 y 14:00 |
| Tooltip de «Toneladas por hora» (hora, real y plan) | No aplica | Pasa |
| «¿Cómo leer?» y «Origen y cifras de control»: cerrar con ✕ y con clic en el fondo, el corte 29/09 B 22:00 se conserva y la columna DAX del origen no cambia | Pasa | Pasa |
| Clics en zonas vacías: ningún visual pasa al frente | Pasa | Pasa |
| Pestañas propias, ida y vuelta; la página 2 recibe la selección | Pasa | Pasa |

Prueba de los 5 segundos: el titular de cada página dice el hallazgo y la tarjeta con borde ámbar de la página 1
señala la cifra que va peor que el plan.

### En el enlace público

Con el mouse real, en Chrome con perfil vacío y sin sesión. En en-US los paneles y el selector se comprobaron
comparando la captura cerrada antes y después de abrir y cerrar: el fotograma vuelve idéntico.

| Prueba | es-ES | en-US |
|---|---|---|
| Página 1 abre y dibuja, sin cuenta | Pasa | Pasa |
| Selector: abrir, `29/09 B` 22:00, cerrar; chip, pie y cifras cambian | Pasa | Pasa |
| La página 2 se alcanza por su pestaña y recibe la selección 29/09 B 22:00 | Pasa | Pasa |
| «¿Cómo leer?» y «Origen y cifras de control»: abrir y cerrar con «Cerrar», en las dos páginas | Pasa | Pasa |
| Tooltip de «Toneladas por hora» en la página 2 (Hora 21:00 a 22:00, Real 8,198 t, Plan 6,800 t) | Pasa | Pasa |
| Volver a la página 1 conserva el corte elegido | Pasa | No se repite |

## Formato de las cifras

Toneladas enteras con coma de miles, porcentajes con un decimal y espacio antes de «%», minutos con un decimal salvo
los enteros, horas en 24 h y desvíos con «−» y «+». Probado en titulares, tarjetas, barra acumulada, lista de acciones,
tabla de equipos, gráfico de Deneb y su tooltip, eventos, pie y panel de origen y cifras de control.

| Idioma del navegador | Resultado |
|---|---|
| es-ES | Pasa |
| en-US | Pasa: mismas cifras y mismos textos; solo cambia el texto propio de Power BI («Pages», «86%») |

El reporte no tiene visuales nativos con cifras: usa HTML Content, Deneb, botones y segmentadores.

## Observaciones

| Observación | Efecto | Qué se hizo |
|---|---|---|
| La primera selección de un turno tarda varios segundos en redibujar el lienzo | Una captura tomada de inmediato sale con las cifras anteriores | Se esperó hasta 12 s antes de capturar; con esa espera todas las selecciones salieron completas |
| Los clics emulados por CDP en Chrome headless abren los paneles pero no ejecutan sus botones «Cerrar» | Los paneles parecían atascados | Se repitió la prueba con el mouse real en Chrome con perfil vacío: cierran al primer clic, en las dos páginas y en los dos idiomas. Es una limitación del método y no del reporte |
| La página 2 se alcanza también por enlace directo con `pageName` | Quien conozca el nombre de la página la abre sin pasar por la pestaña | Solo se anota: el contenido de la página 2 forma parte de lo que se publicó |
