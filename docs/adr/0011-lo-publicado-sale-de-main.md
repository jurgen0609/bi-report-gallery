# ADR 0011: lo que se publica de cada reporte con código de Publish to Web sale de `main`

- Estado: aceptada
- Fecha: 2026-12-08
- Modificada: 2026-12-09, V2 Operaciones, R7
- Tramo: V1 Finanzas, R7

## Contexto

Cada reporte de la vitrina que se publica con un código de Publish to Web tiene su informe en «Mi área de trabajo»:
lo que se cargue con ese nombre lo ve cualquiera con el enlace público, sin iniciar sesión. Hoy son `finanzas-banca`
(desde el 2026-12-08, [`servicio.md`](../../reportes/finanzas-banca/qa/servicio.md)) y `operaciones-mineria` (desde el
2026-12-09, [`servicio.md`](../../reportes/operaciones-mineria/qa/servicio.md)). La cuenta tiene licencia gratuita. La
automatización corre Power BI Desktop en una sesión aparte de Windows, donde el inicio de sesión de Desktop falla, así
que no se puede usar el botón «Publicar».

## Decisión

- Con el nombre de un reporte que tiene código de Publish to Web solo se publica el PBIP que está en `main`.
- La vía es un `.pbix` generado desde el PBIP de ese commit y cargado en el servicio con «Importar», reemplazando el
  informe.
- Los cambios de una rama se prueban en Power BI Desktop. Si hace falta probarlos en el servicio, se cargan con otro
  nombre, sin código para insertar, y se borran al terminar.
- El commit publicado queda anotado en el `qa/servicio.md` de cada reporte.

## Alternativas

- Publicar desde Power BI Desktop: bloqueado, porque Desktop no inicia sesión en la sesión de la automatización.
- Publicar una rama con el mismo nombre para probarla: expondría al público trabajo sin revisar ni mergear.
- Pipelines de despliegue de Power BI: piden capacidad de pago.
- Un ADR nuevo para `operaciones-mineria`: es la misma decisión aplicada a un segundo reporte, y dos ADR dirían lo mismo.

## Consecuencias

Lo público siempre corresponde a un commit que pasó la suite completa. A cambio, cada merge que toque el PBIP de un
reporte publicado obliga a republicar a mano y a volver a comprobar el enlace, que tiene una caché de hasta una hora.
Nada en el CI detecta que lo publicado quedó atrás de `main`.
