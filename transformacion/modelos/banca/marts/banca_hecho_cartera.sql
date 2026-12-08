-- Propósito : entrega el hecho cartera del banco.
-- Entradas  : stg_banca_cartera.
-- Salidas   : gold/banca/hecho_cartera.parquet; una fila por mes, ejecutivo, producto, segmento y estado.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_cartera.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdFecha
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , Estado
    , Saldo
    , NumeroCreditos
    , SaldoProvisiones
FROM {{ ref('stg_banca_cartera') }}
ORDER BY IdFecha, IdEjecutivo, IdProducto, IdSegmento, Estado
