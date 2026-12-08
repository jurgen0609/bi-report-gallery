-- Propósito : reparte el tiempo de cada equipo por hora del turno, cortando cada intervalo en su borde.
-- Entradas  : mineria_hecho_estado, mineria_dim_turno y mineria_dim_hora.
-- Salidas   : gold/mineria/hecho_tiempo_hora.parquet; una fila por turno, hora, equipo, categoría y causa.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_tiempo_hora.parquet',
    options={'compression': 'zstd'}
) }}

WITH Hora AS (
    SELECT
        trn.IdTurno
        , hor.IdHora
        , trn.FechaHoraInicio + TO_HOURS(hor.IdHora - 1) AS Desde
        , trn.FechaHoraInicio + TO_HOURS(hor.IdHora) AS Hasta
    FROM {{ ref('mineria_dim_turno') }} AS trn
    CROSS JOIN {{ ref('mineria_dim_hora') }} AS hor
)

SELECT
    est.IdTurno
    , hor.IdHora
    , est.IdEquipo
    , est.IdCategoria
    , est.IdCausa
    , CAST(
        SUM(DATE_DIFF('second', GREATEST(est.FechaHoraInicio, hor.Desde), LEAST(est.FechaHoraFin, hor.Hasta))) / 60
        AS DECIMAL(5, 1)
    ) AS Minutos
FROM {{ ref('mineria_hecho_estado') }} AS est
INNER JOIN Hora AS hor
    ON
        est.IdTurno = hor.IdTurno
        AND est.FechaHoraInicio < hor.Hasta
        AND est.FechaHoraFin > hor.Desde
GROUP BY est.IdTurno, hor.IdHora, est.IdEquipo, est.IdCategoria, est.IdCausa
ORDER BY est.IdTurno, hor.IdHora, est.IdEquipo, est.IdCategoria, est.IdCausa
