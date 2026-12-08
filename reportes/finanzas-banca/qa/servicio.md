# Validación en el servicio: finanzas-banca

Prueba del reporte publicado, en la vista de lectura de Power BI.

## Publicación

| Dato | Valor |
|---|---|
| Fecha | 2026-12-08 |
| Commit publicado | `becf030`, republicado tras R7; la primera publicación, en R6, fue `e0ba563` |
| Destino | Mi área de trabajo, reemplazando el informe `finanzas-banca` |
| Vía | `.pbix` generado desde el PBIP del commit y cargado con «Importar» |
| Cuadre previo | 278 de 278 cifras |
| Guardas previas | gate de reporte, cuadre, lint y seguridad en GO |
| Publish to Web | [abrir el reporte](https://app.powerbi.com/view?r=eyJrIjoiZDkzNzkxMDItNTc1Yi00YThlLTgwNTgtZjE3NjE3ODI5ZWYyIiwidCI6IjcwMTVkNGQxLTA2YmMtNDg0MS04NmM3LTBhOWQxMmZiYTgyZiIsImMiOjR9) |

## Enlace público

Abierto en Chrome con un perfil vacío, sin sesión: no pide cuenta y dibuja las dos páginas. Segundos desde la
navegación hasta el último cambio de imagen, a 1920 x 1080, dos cargas en frío por caso.

| Página | es-ES | en-US |
|---|---|---|
| 01 Resultados frente al plan | 7.9 y 6.9 | 8.8 y 7.4 |
| 02 Estado de resultados y cartera | 6.1 y 5.8 | 7.3 y 7.1 |

## Pruebas funcionales

En la vista de lectura del servicio con el navegador en es-ES.

| Prueba | Página 1 | Página 2 |
|---|---|---|
| Estado por defecto (mes de cierre setiembre, paneles cerrados) | Pasa | Pasa |
| Mes de cierre en junio y enero: titular, cifras y gráficos cambian | Pasa | Pasa |
| El mes de cierre se mantiene al cambiar de página | Pasa | Pasa |
| Tooltips de los gráficos | Pasa: puente, acumulado y cierre | Pasa: utilidad por mes y morosidad |
| «¿Cómo leer?»: cerrar con «Cerrar» y con clic en el fondo | Pasa | Pasa |
| «Origen y cifras de control»: cerrar con «Cerrar» y con clic en el fondo | Pasa | Pasa |
| Clics en zonas vacías: ningún visual pasa al frente | Pasa | Pasa |
| «Restablecer valores predeterminados» | Pasa | No se repite: es del informe |
| Navegación entre páginas | Pasa | Pasa |

La tabla del estado de resultados es un visual HTML sin tooltip, por diseño.

En el enlace público con el navegador en en-US pasan, en las dos páginas, los dos paneles con sus dos formas de
cierre y la navegación; en la página 1, además, el mes de cierre en junio y enero y los clics en zonas vacías. Los
tooltips en en-US se probaron en el servicio. El enlace público no tiene «Restablecer valores predeterminados».

Prueba de los 5 segundos: el titular de cada página dice el hallazgo y la única tarjeta con borde rojo de la
página 1 señala la cifra que va peor que el plan.

## Formato de las cifras

Coma de miles, punto decimal, M para millones. Probado en titulares, tarjetas, puente, acumulado, cierre, tabla,
utilidad por mes, cartera, panel de cifras de control y tooltips.

| Idioma del navegador | Resultado |
|---|---|
| es-ES | Pasa |
| en-US | Pasa: mismas cifras y mismos textos |

El reporte no tiene visuales nativos con cifras: usa HTML Content, Deneb, botones y segmentadores.

## Resueltas en R7

Las dos observaciones de la prueba son del gráfico acumulado. Se corrigieron en su spec y se verificaron el 2026-12-08
en Power BI Desktop; el informe publicado las recibe al republicar desde `main`
([ADR 0011](../../../docs/adr/0011-lo-publicado-sale-de-main.md)).

| Observación | Corrección | Cómo se verificó |
|---|---|---|
| Con mes de cierre en enero, el acumulado real es un solo punto y no se dibujaba ninguna marca | Punto relleno en el cierre del real, en todos los meses | Mes de cierre en enero: el punto se ve junto a «Ene 154.4» y su tooltip responde |
| Los meses de forecast no tenían tooltip propio | Tooltip con el forecast y el plan acumulados | Puntero sobre noviembre: «FC acumulado 1,551.6 M» y «PL acumulado 1,497.5 M» |
