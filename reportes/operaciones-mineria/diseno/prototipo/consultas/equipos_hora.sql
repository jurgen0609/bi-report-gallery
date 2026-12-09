-- Propósito : da las toneladas de cada equipo en cada hora del turno de referencia, para la línea de su fila.
-- Entradas  : las vistas mineria_dim_turno, mineria_dim_equipo, mineria_dim_hora y mineria_hecho_ciclo.
-- Salidas   : una fila por equipo y hora (28 × 12 filas). Un camión suma lo que descarga; una pala, lo que carga.
WITH Referencia AS (
    SELECT IdTurno
    FROM mineria_dim_turno
    WHERE EsReferencia
)

, Produccion AS (
    SELECT
        cic.IdEquipo
        , cic.IdHora
        , cic.Toneladas
    FROM mineria_hecho_ciclo AS cic
    INNER JOIN Referencia AS tre
        ON cic.IdTurno = tre.IdTurno
    WHERE cic.IdHora IS NOT NULL
    UNION ALL
    SELECT
        cic.IdPala AS IdEquipo
        , cic.IdHora
        , cic.Toneladas
    FROM mineria_hecho_ciclo AS cic
    INNER JOIN Referencia AS tre
        ON cic.IdTurno = tre.IdTurno
    WHERE cic.IdHora IS NOT NULL
)

SELECT
    equ.IdEquipo
    , hor.IdHora
    , COALESCE(SUM(pro.Toneladas), 0) AS ToneladasT
FROM mineria_dim_equipo AS equ
CROSS JOIN mineria_dim_hora AS hor
LEFT JOIN Produccion AS pro
    ON
        equ.IdEquipo = pro.IdEquipo
        AND hor.IdHora = pro.IdHora
GROUP BY equ.IdEquipo, hor.IdHora
ORDER BY equ.IdEquipo, hor.IdHora
