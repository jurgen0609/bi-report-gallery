-- Propósito : compara las toneladas reales de cada hora del turno de referencia con su plan horario.
-- Entradas  : las vistas mineria_dim_turno, mineria_dim_hora, mineria_hecho_ciclo y mineria_hecho_plan_hora.
-- Salidas   : una fila por hora del turno (12 filas). Una tonelada cuenta en la hora de su descarga (D8 de la spec).
WITH Referencia AS (
    SELECT
        IdTurno
        , Letra
    FROM mineria_dim_turno
    WHERE EsReferencia
)

, RealHora AS (
    SELECT
        cic.IdHora
        , SUM(cic.Toneladas) AS RealT
    FROM mineria_hecho_ciclo AS cic
    INNER JOIN Referencia AS tre
        ON cic.IdTurno = tre.IdTurno
    WHERE cic.IdHora IS NOT NULL
    GROUP BY cic.IdHora
)

, PlanHora AS (
    SELECT
        pln.IdHora
        , SUM(pln.Toneladas) AS PlanT
    FROM mineria_hecho_plan_hora AS pln
    INNER JOIN Referencia AS tre
        ON pln.IdTurno = tre.IdTurno
    GROUP BY pln.IdHora
)

SELECT
    hor.IdHora
    , pln.PlanT
    , CASE tre.Letra WHEN 'A' THEN hor.HoraTurnoA ELSE hor.HoraTurnoB END AS HoraInicio
    , CASE tre.Letra WHEN 'A' THEN hor.CorteTurnoA ELSE hor.CorteTurnoB END AS HoraFin
    , COALESCE(rea.RealT, 0) AS RealT
FROM mineria_dim_hora AS hor
CROSS JOIN Referencia AS tre
INNER JOIN PlanHora AS pln
    ON hor.IdHora = pln.IdHora
LEFT JOIN RealHora AS rea
    ON hor.IdHora = rea.IdHora
ORDER BY hor.IdHora
