# ADR 0001: un solo repo para todos los reportes

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V0 paso 1

## Contexto

La galería suma cinco reportes de distinto sector y nivel que comparten design system, generador de datos,
proyecto de dbt, herramientas de calidad y CI. Dos de ellos describen la misma empresa ficticia y comparten
dimensiones.

## Decisión

Un repo, `bi-report-gallery`, con una carpeta por reporte en `reportes/` y lo común en la raíz. El reporte de
mesa de servicio sigue en su repo propio, porque incluye la ingesta de punta a punta.

## Alternativas

- Un repo por reporte: duplica herramientas y CI cinco veces, y cada mejora se copia a mano.
- Un repo de herramientas y uno por reporte: exige versionar y publicar un paquete para un solo autor.

## Consecuencias

Una mejora de una herramienta llega a todos los reportes a la vez. El CI y el gate recorren `reportes/`, y un
cambio en lo común puede romper un reporte ya publicado: la suite completa corre antes de cada merge.
