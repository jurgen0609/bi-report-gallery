-- Propósito : deriva la cartera de cada ejecutivo de los productos que coloca (D14).
-- Entradas  : banca_hecho_desembolso y banca_dim_producto.
-- Salidas   : gold/banca/dim_cartera_ejecutivo.parquet; una fila por ejecutivo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_cartera_ejecutivo.parquet',
    options={'compression': 'zstd'}
) }}

SELECT DISTINCT
    des.IdEjecutivo
    , CASE
        WHEN prd.NombreProducto = 'Empresas' THEN 'Empresa'
        WHEN prd.NombreProducto = 'MYPE' THEN 'Pyme'
        WHEN prd.NombreProducto IN ('Consumo', 'Hipotecario') THEN 'Personas'
    END AS Cartera
FROM {{ ref('banca_hecho_desembolso') }} AS des
INNER JOIN {{ ref('banca_dim_producto') }} AS prd
    ON des.IdProducto = prd.IdProducto
ORDER BY des.IdEjecutivo
