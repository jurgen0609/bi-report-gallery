-- Propósito : entrega el hecho solicitud del banco.
-- Entradas  : stg_banca_solicitud.
-- Salidas   : gold/banca/hecho_solicitud.parquet; una fila por solicitud.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_solicitud.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdSolicitud
    , CodigoSolicitud
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , IdFechaIngreso
    , IdFechaDecision
    , IdFechaDesembolso
    , IdDesembolso
    , Estado
    , MontoSolicitado
    , DiasRespuesta
FROM {{ ref('stg_banca_solicitud') }}
ORDER BY IdSolicitud
