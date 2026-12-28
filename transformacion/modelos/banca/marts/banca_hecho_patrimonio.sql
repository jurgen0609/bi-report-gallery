-- Propósito : entrega el hecho patrimonio del banco.
-- Entradas  : stg_banca_patrimonio.
-- Salidas   : gold/banca/hecho_patrimonio.parquet; una fila por mes y escenario.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_patrimonio.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdFecha
    , IdEscenario
    , PatrimonioCierre
    , Dividendo
FROM {{ ref('stg_banca_patrimonio') }}
ORDER BY IdFecha, IdEscenario
