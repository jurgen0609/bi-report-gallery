-- Propósito : agrupa las paradas del turno de referencia en eventos con su hora, para la lista de eventos.
-- Entradas  : las vistas mineria_dim_turno, mineria_dim_equipo, mineria_dim_categoria, mineria_dim_causa y
--             mineria_hecho_estado de galeria.duckdb.
-- Salidas   : una fila por causa e inicio, con los equipos que afecta y los minutos que suman. Los minutos se cuentan
--             desde el inicio del turno, para que cada corte filtre lo que ya se sabía a esa hora.
WITH Referencia AS (
    SELECT
        IdTurno
        , FechaHoraInicio
    FROM mineria_dim_turno
    WHERE EsReferencia
)

-- Un evento es una parada fuera del ciclo: las colas viven en la regla A2, y la inspección y el refrigerio son la
-- rutina de todo turno.
, Parada AS (
    SELECT
        est.IdEquipo
        , cat.NombreCategoria AS Categoria
        , cau.NombreCausa AS Causa
        , est.FechaHoraInicio
        , est.FechaHoraFin
        , est.FechaHoraFinPrevisto
        , est.Minutos
        , tre.FechaHoraInicio AS FechaHoraInicioTurno
    FROM mineria_hecho_estado AS est
    INNER JOIN Referencia AS tre
        ON est.IdTurno = tre.IdTurno
    INNER JOIN mineria_dim_categoria AS cat
        ON est.IdCategoria = cat.IdCategoria
    INNER JOIN mineria_dim_causa AS cau
        ON est.IdCausa = cau.IdCausa
    WHERE
        cat.NombreCategoria <> 'Productivo'
        AND cau.NombreCausa NOT IN (
            'Cola en pala', 'Cola en destino', 'Espera de camión', 'Inspección de inicio de turno', 'Refrigerio'
        )
)

SELECT
    par.Categoria
    , par.Causa
    , STRFTIME(par.FechaHoraInicio, '%H:%M') AS HoraInicio
    , STRFTIME(par.FechaHoraFin, '%H:%M') AS HoraFin
    , STRFTIME(MIN(par.FechaHoraFinPrevisto), '%H:%M') AS HoraFinPrevisto
    , DATE_DIFF('minute', par.FechaHoraInicioTurno, par.FechaHoraInicio) AS MinutoInicio
    , DATE_DIFF('minute', par.FechaHoraInicioTurno, par.FechaHoraFin) AS MinutoFin
    , COUNT(*) AS Equipos
    , STRING_AGG(equ.CodigoEquipo, ', ' ORDER BY equ.CodigoEquipo) AS CodigosEquipo
    , SUM(par.Minutos) AS MinutosEquipo
FROM Parada AS par
INNER JOIN mineria_dim_equipo AS equ
    ON par.IdEquipo = equ.IdEquipo
GROUP BY par.Categoria, par.Causa, par.FechaHoraInicio, par.FechaHoraFin, par.FechaHoraInicioTurno
ORDER BY par.FechaHoraInicio, par.Causa
