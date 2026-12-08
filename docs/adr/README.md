# Registro de decisiones de arquitectura (ADR)

Cada decisión que cambia cómo se construye el repo queda en un ADR con contexto, decisión, alternativas
descartadas y consecuencias, según la [plantilla](plantilla.md). La decisión no se reescribe: si cambia, se
agrega un ADR que la reemplaza.

| ADR | Decisión | Tramo | Fecha | Estado |
|---|---|---|---|---|
| [0001](0001-monorepo.md) | Un solo repo para todos los reportes | V0 paso 1 | 2026-12-07 | aceptada |
| [0002](0002-datos-deterministas.md) | La misma semilla da los mismos bytes | V0 paso 2 | 2026-12-07 | aceptada |
| [0003](0003-dbt-sobre-duckdb.md) | dbt sobre DuckDB escribe el gold en Parquet | V0 paso 3 | 2026-12-07 | aceptada |
| [0004](0004-herramientas-y-gate.md) | Un gate con veredicto recorre cada reporte | V0 paso 4 | 2026-12-07 | aceptada |
| [0005](0005-ci-por-niveles.md) | Lo crucial en cada PR y la suite completa en el pase a producción | V0 paso 6 | 2026-12-07 | aceptada |
| [0006](0006-pbip-cero-por-nivel.md) | Un PBIP cero por nivel prueba la cadena completa antes del primer reporte | V0 paso 6 | 2026-12-07 | aceptada |
