-- Propósito : entrega el hecho de ventas del reporte de muestra.
-- Entradas  : stg_muestra_venta.
-- Salidas   : gold/muestra/hecho_venta.parquet; una fila por venta.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/muestra/hecho_venta.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdVenta
    , IdFecha
    , IdTienda
    , MontoVenta
FROM {{ ref('stg_muestra_venta') }}
ORDER BY IdVenta
