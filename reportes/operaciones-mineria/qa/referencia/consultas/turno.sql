-- Propósito : identifica el turno de referencia y su plan, para la cabecera y la barra del turno.
-- Entradas  : las vistas dim_turno, dim_equipo y hecho_plan_hora de los Parquet de gold.
-- Salidas   : una fila: el turno, su plan en toneladas métricas secas y la flota por tipo de equipo.
WITH Referencia AS (
    SELECT
        IdTurno
        , NombreTurno
        , Letra
        , STRFTIME(FechaHoraInicio, '%H:%M') AS HoraInicio
        , STRFTIME(FechaHoraFin, '%H:%M') AS HoraFin
    FROM dim_turno
    WHERE EsReferencia
)

, PlanTurno AS (
    SELECT SUM(pln.Toneladas) AS PlanTurnoT
    FROM hecho_plan_hora AS pln
    INNER JOIN Referencia AS tre
        ON pln.IdTurno = tre.IdTurno
)

, Flota AS (
    SELECT
        COUNT(*) FILTER (WHERE Tipo = 'Pala') AS Palas
        , COUNT(*) FILTER (WHERE Tipo = 'Camión') AS Camiones
    FROM dim_equipo
)

SELECT
    tre.IdTurno
    , tre.NombreTurno
    , tre.Letra
    , tre.HoraInicio
    , tre.HoraFin
    , pln.PlanTurnoT
    , flo.Palas
    , flo.Camiones
FROM Referencia AS tre
CROSS JOIN PlanTurno AS pln
CROSS JOIN Flota AS flo
