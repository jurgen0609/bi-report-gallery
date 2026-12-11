-- Propósito : agrega el embudo por día de ingreso, que es lo que importa el modelo de Comercial.
-- Entradas  : banca_hecho_solicitud, banca_hecho_desembolso y stg_banca_parametro_solicitud.
-- Salidas   : gold/banca/hecho_solicitud_dia.parquet; una fila por día de ingreso, agencia,
--             ejecutivo, producto, segmento y estado.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/hecho_solicitud_dia.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    sol.IdFechaIngreso AS IdFecha
    , sol.IdAgencia
    , sol.IdEjecutivo
    , sol.IdProducto
    , sol.IdSegmento
    , sol.Estado
    , CAST(COUNT(*) AS INTEGER) AS NumeroSolicitudes
    , CAST(SUM(sol.MontoSolicitado) AS DECIMAL(18, 4)) AS MontoSolicitado
    , CAST(COALESCE(SUM(des.Monto), 0) AS DECIMAL(18, 4)) AS MontoDesembolsado
    , CAST(COALESCE(SUM(sol.DiasRespuesta), 0) AS INTEGER) AS DiasRespuestaTotal
    , CAST(COUNT(*) FILTER (WHERE sol.DiasRespuesta <= par.EstandarDias) AS INTEGER)
        AS DecididasEnEstandar
FROM {{ ref('banca_hecho_solicitud') }} AS sol
INNER JOIN {{ ref('stg_banca_parametro_solicitud') }} AS par
    ON sol.IdProducto = par.IdProducto
LEFT JOIN {{ ref('banca_hecho_desembolso') }} AS des
    ON sol.IdDesembolso = des.IdDesembolso
GROUP BY sol.IdFechaIngreso, sol.IdAgencia, sol.IdEjecutivo, sol.IdProducto, sol.IdSegmento, sol.Estado
ORDER BY IdFecha, sol.IdAgencia, sol.IdEjecutivo, sol.IdProducto, sol.IdSegmento, sol.Estado
