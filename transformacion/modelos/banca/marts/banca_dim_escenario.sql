-- Propósito : entrega la dimensión de escenarios del banco.
-- Entradas  : datos/banca/escenario.parquet.
-- Salidas   : gold/banca/dim_escenario.parquet; una fila por escenario.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_escenario.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdEscenario
    , CodigoEscenario
    , NombreEscenario
FROM {{ source('banca', 'escenario') }}
ORDER BY IdEscenario
