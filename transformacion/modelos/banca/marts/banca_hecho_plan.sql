-- Propósito : entrega el hecho plan del banco.
-- Entradas  : stg_banca_plan.
-- Salidas   : gold/banca/hecho_plan.parquet; una fila por mes, escenario, agencia, producto y rubro o meta.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_plan.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdFecha
    , IdAgencia
    , IdProducto
    , IdRubro
    , IdEscenario
    , Monto
FROM {{ ref('stg_banca_plan') }}
ORDER BY IdFecha, IdEscenario, IdAgencia, IdProducto, IdRubro
