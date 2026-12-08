-- Propósito : entrega la dimensión de ejecutivos del banco.
-- Entradas  : datos/banca/ejecutivo.parquet.
-- Salidas   : gold/banca/dim_ejecutivo.parquet; una fila por ejecutivo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_ejecutivo.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdEjecutivo
    , CodigoEjecutivo
    , IdAgencia
FROM {{ source('banca', 'ejecutivo') }}
ORDER BY IdEjecutivo
