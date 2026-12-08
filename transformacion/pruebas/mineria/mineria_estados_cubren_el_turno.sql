-- Propósito : los intervalos de cada equipo empiezan con el turno, se suceden sin cruces y terminan con él.
-- Entradas  : mineria_hecho_estado y mineria_dim_turno.
-- Salidas   : una fila por intervalo que no continúa al anterior o por equipo que no llega al fin del turno.
WITH Sucesion AS (
    SELECT
        est.IdTurno
        , est.IdEquipo
        , est.FechaHoraInicio
        , est.FechaHoraFin
        , trn.FechaHoraFin AS FinTurno
        , COALESCE(
            LAG(est.FechaHoraFin) OVER (
                PARTITION BY est.IdTurno, est.IdEquipo
                ORDER BY est.FechaHoraInicio
            ), trn.FechaHoraInicio
        ) AS FinAnterior
    FROM {{ ref('mineria_hecho_estado') }} AS est
    INNER JOIN {{ ref('mineria_dim_turno') }} AS trn
        ON est.IdTurno = trn.IdTurno
)

SELECT
    IdTurno
    , IdEquipo
    , FechaHoraInicio
FROM Sucesion
WHERE FechaHoraInicio <> FinAnterior
UNION ALL
SELECT
    IdTurno
    , IdEquipo
    , MAX(FechaHoraFin) AS FechaHoraInicio
FROM Sucesion
GROUP BY IdTurno, IdEquipo, FinTurno
HAVING MAX(FechaHoraFin) <> FinTurno
