-- Propósito : entrega el hecho desembolso del banco.
-- Entradas  : stg_banca_desembolso.
-- Salidas   : gold/banca/hecho_desembolso.parquet; una fila por operación desembolsada.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_desembolso.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdDesembolso
    , CodigoOperacion
    , IdFecha
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , Monto
    , TasaEfectivaAnual
    , PlazoMeses
FROM {{ ref('stg_banca_desembolso') }}
ORDER BY IdDesembolso
