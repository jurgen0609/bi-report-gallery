# ADR 0003: dbt sobre DuckDB escribe el gold en Parquet

- Estado: aceptada
- Fecha: 2026-12-07
- Tramo: V0 paso 3

## Contexto

Cada reporte necesita una estrella con pruebas declarativas, sin un servidor que mantener, y Power BI tiene
que importarla. Los datos son chicos y se publican como una foto con fecha de corte fija.

## Decisión

Un proyecto de dbt-core 1.12.7 con dbt-duckdb 1.11.1 en `transformacion/`, con una carpeta de modelos por
reporte. Los marts usan la materialización `external` y escriben `gold/<reporte>/*.parquet` ordenado por su
clave; DuckDB corre con un solo hilo. Cada sector compara en SQL sus cifras de control con las del manifiesto
del generador (`cifras_igual_al_manifiesto`). El perfil no tiene credenciales y se versiona.

## Alternativas

- SQL Server en contenedor, como en mesa de servicio: aquí no hay ingesta incremental que justifique un servidor.
- SQL suelto sobre DuckDB: habría que construir a mano el orden, las pruebas y el linaje.
- dbt v2: salió hace poco y dbt-duckdb 1.11 es un adaptador de dbt Core v1.

## Consecuencias

El gold se reconstruye completo en cada corrida. sqlfluff analiza los modelos con el templater de Jinja y los
builtins de dbt, sin compilar el proyecto. El paso a dbt v2 queda como decisión aparte.
