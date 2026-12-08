-- Propósito : entrega la dimensión de líneas del estado de resultados y metas del banco.
-- Entradas  : datos/banca/rubro.parquet.
-- Salidas   : gold/banca/dim_rubro.parquet; una fila por línea, total o meta.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_rubro.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdRubro
    , CodigoRubro
    , NombreRubro
    , Signo
    , Tipo
    , EsTotal
    , NivelTotal
    , EsSaldo
FROM {{ source('banca', 'rubro') }}
ORDER BY IdRubro
