-- Propósito : entrega las causas de tiempo.
-- Entradas  : datos/mineria/causa.parquet.
-- Salidas   : gold/mineria/dim_causa.parquet; una fila por causa.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_causa.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdCausa
    , NombreCausa
    , IdCategoria
FROM {{ source('mineria', 'causa') }}
ORDER BY IdCausa
