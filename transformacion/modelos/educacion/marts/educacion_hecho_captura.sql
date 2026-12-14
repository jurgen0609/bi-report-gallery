-- Propósito : entrega los abandonos hallados según el porcentaje de alumnos contactados.
-- Entradas  : datos/educacion/modelo/captura.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_captura.parquet; una fila por percentil y método.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_captura.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Percentil
    , Metodo
    , Contactados
    , Hallados
    , Recall
FROM {{ source('educacion_modelo', 'captura') }}
ORDER BY Percentil, Metodo
