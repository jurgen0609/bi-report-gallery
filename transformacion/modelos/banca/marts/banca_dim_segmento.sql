-- Propósito : entrega la dimensión de segmentos del banco.
-- Entradas  : datos/banca/segmento.parquet.
-- Salidas   : gold/banca/dim_segmento.parquet; una fila por segmento.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_segmento.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdSegmento
    , NombreSegmento
FROM {{ source('banca', 'segmento') }}
ORDER BY IdSegmento
