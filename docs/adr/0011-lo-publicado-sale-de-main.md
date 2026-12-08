# ADR 0011: lo que se publica como `finanzas-banca` sale de `main`

- Estado: aceptada
- Fecha: 2026-12-08
- Tramo: V1 Finanzas, R7

## Contexto

El informe `finanzas-banca` de «Mi área de trabajo» tiene un código de Publish to Web desde el 2026-12-08: lo que se
cargue con ese nombre lo ve cualquiera con el [enlace público](../../reportes/finanzas-banca/qa/servicio.md), sin
iniciar sesión. La cuenta tiene licencia gratuita. La automatización corre Power BI Desktop en una sesión aparte de
Windows, donde el inicio de sesión de Desktop falla, así que no se puede usar el botón «Publicar».

## Decisión

- Con el nombre `finanzas-banca` solo se publica el PBIP que está en `main`.
- La vía es un `.pbix` generado desde el PBIP de ese commit y cargado en el servicio con «Importar», reemplazando el
  informe.
- Los cambios de una rama se prueban en Power BI Desktop. Si hace falta probarlos en el servicio, se cargan con otro
  nombre, sin código para insertar, y se borran al terminar.
- El commit publicado queda anotado en `reportes/finanzas-banca/qa/servicio.md`.

## Alternativas

- Publicar desde Power BI Desktop: bloqueado, porque Desktop no inicia sesión en la sesión de la automatización.
- Publicar una rama con el mismo nombre para probarla: expondría al público trabajo sin revisar ni mergear.
- Pipelines de despliegue de Power BI: piden capacidad de pago.

## Consecuencias

Lo público siempre corresponde a un commit que pasó la suite completa. A cambio, cada merge que toque el PBIP obliga
a republicar a mano y a volver a comprobar el enlace, que tiene una caché de hasta una hora. Nada en el CI detecta que
lo publicado quedó atrás de `main`.
