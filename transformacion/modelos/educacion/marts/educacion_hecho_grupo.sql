-- Propósito : entrega el desempeño del método de la lista por grupo de alumnos.
-- Entradas  : datos/educacion/modelo/grupo.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_grupo.parquet; una fila por rasgo y grupo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_grupo.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Rasgo
    , Grupo
    , Alumnos
    , Abandonos
    , EnCapacidad
    , Recall
    , Brier
    , GrupoChico
FROM {{ source('educacion_modelo', 'grupo') }}
ORDER BY Rasgo, Grupo
