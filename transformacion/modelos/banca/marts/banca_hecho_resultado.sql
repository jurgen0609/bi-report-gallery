-- Propósito : entrega el hecho resultado del banco.
-- Entradas  : stg_banca_resultado.
-- Salidas   : gold/banca/hecho_resultado.parquet; una fila por mes, agencia, producto y rubro.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_resultado.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdFecha
    , IdAgencia
    , IdProducto
    , IdRubro
    , Monto
FROM {{ ref('stg_banca_resultado') }}
ORDER BY IdFecha, IdAgencia, IdProducto, IdRubro
