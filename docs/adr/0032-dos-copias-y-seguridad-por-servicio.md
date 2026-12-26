# ADR 0032: Retención tiene dos copias del modelo y la seguridad vive en la interna

- Estado: aceptada
- Fecha: 2026-12-26
- Tramo: V5 Retención, bloque 5

## Contexto

El reporte se publica en la web para que se vea sin cuenta, y además cada jefatura de servicio debe leer solo lo suyo.
Publish to Web no admite la seguridad por filas, y la capacidad de Fabric en la que se cargan los datos dura 60 días.

## Decisión

- La copia pública, `pbip/`, importa el gold versionado en Parquet y no lleva rol.
- La copia interna, `fabric/sm_retencion_interna.SemanticModel`, no se edita: la genera
  `herramientas/armar_copia_interna.py` desde la pública. Cambia el origen de cada tabla al Warehouse y suma la tabla
  `Acceso` y el rol «Lector por servicio». Una prueba exige que lo versionado sea lo que se genera.
- El rol filtra `Servicio` por los servicios de la cuenta en `Acceso`, y `Acceso` por la misma cuenta. RRHH y la
  dirección de enfermería usan el mismo rol con los 10 servicios.
- `dim_persona` no entra al modelo: ningún filtro va de `Servicio` a la persona, así que la seguridad no la alcanzaría.
- La prueba (`herramientas/probar_rls.ps1`) consulta el modelo en Desktop como cada cuenta y deja su evidencia en
  `qa/rls.json`.

## Alternativas

- **Una sola copia con el rol.** Descartada: no se puede publicar en la web.
- **Mantener las dos copias a mano.** Descartada: cada cambio de una medida habría que repetirlo y compararlo.
- **Direct Lake en la interna.** Descartada: la copia dejaría de ser el mismo modelo que la pública, y al vencer la
  prueba no quedaría forma de probarla.

## Consecuencias

- Un cambio en el modelo público obliga a regenerar la interna y a correr otra vez la prueba de seguridad.
- La interna se puede probar sin Fabric, con los Parquet, porque el rol no depende del origen.
- El servidor y la base del Warehouse quedan vacíos en el repo y se asignan en cada área de trabajo.
