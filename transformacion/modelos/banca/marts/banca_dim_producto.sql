-- Propósito : entrega la dimensión de productos del banco.
-- Entradas  : datos/banca/producto.parquet.
-- Salidas   : gold/banca/dim_producto.parquet; una fila por producto, más «Sin producto».
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_producto.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdProducto
    , NombreProducto
    , DescripcionProducto
FROM {{ source('banca', 'producto') }}
ORDER BY IdProducto
