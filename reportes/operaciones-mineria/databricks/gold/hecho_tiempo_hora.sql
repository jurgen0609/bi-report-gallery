-- Propósito : reparte el tiempo de cada equipo por hora del turno, cortando cada intervalo en su borde.
-- Entradas  : hecho_estado, dim_turno y dim_hora.
-- Salidas   : la tabla hecho_tiempo_hora; una fila por turno, hora, equipo, categoría y causa.
WITH Hora AS (
    SELECT
        trn.IdTurno
        , hor.IdHora
        , TIMESTAMPADD(HOUR, hor.IdHora - 1, trn.FechaHoraInicio) AS Desde
        , TIMESTAMPADD(HOUR, hor.IdHora, trn.FechaHoraInicio) AS Hasta
    FROM dim_turno AS trn
    CROSS JOIN dim_hora AS hor
)

SELECT
    est.IdTurno
    , hor.IdHora
    , est.IdEquipo
    , est.IdCategoria
    , est.IdCausa
    , CAST(
        SUM(TIMESTAMPDIFF(SECOND, GREATEST(est.FechaHoraInicio, hor.Desde), LEAST(est.FechaHoraFin, hor.Hasta))) / 60
        AS DECIMAL(5, 1)
    ) AS Minutos
FROM hecho_estado AS est
INNER JOIN Hora AS hor
    ON
        est.IdTurno = hor.IdTurno
        AND est.FechaHoraInicio < hor.Hasta
        AND est.FechaHoraFin > hor.Desde
GROUP BY est.IdTurno, hor.IdHora, est.IdEquipo, est.IdCategoria, est.IdCausa
