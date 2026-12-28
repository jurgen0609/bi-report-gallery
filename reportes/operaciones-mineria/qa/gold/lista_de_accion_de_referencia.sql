-- Propósito : la lista de acción del turno de referencia a las 14:00 es la fijada en la spec, C10.
-- Entradas  : hecho_accion y las dimensiones de turno, hora, equipo y regla.
-- Salidas   : una fila por acción que falta o sobra; sin filas, la prueba pasa.
WITH Fijada (CodigoEquipo, CodigoRegla) AS (
    VALUES
    ('C-14', 'A1')
    , ('P-03', 'A2')
    , ('C-07', 'A3')
    , ('P-04', 'A4')
)

, Calculada AS (
    SELECT
        eqp.CodigoEquipo
        , reg.CodigoRegla
    FROM hecho_accion AS acc
    INNER JOIN dim_turno AS trn
        ON acc.IdTurno = trn.IdTurno
    INNER JOIN dim_hora AS hor
        ON acc.IdHora = hor.IdHora
    INNER JOIN dim_equipo AS eqp
        ON acc.IdEquipo = eqp.IdEquipo
    INNER JOIN dim_regla AS reg
        ON acc.IdRegla = reg.IdRegla
    WHERE trn.EsReferencia AND hor.CorteTurnoA = '14:00'
)

SELECT
    esp.CodigoEquipo AS EquipoEsperado
    , esp.CodigoRegla AS ReglaEsperada
    , cal.CodigoEquipo AS EquipoSql
    , cal.CodigoRegla AS ReglaSql
FROM Fijada AS esp
FULL OUTER JOIN Calculada AS cal
    ON
        esp.CodigoEquipo = cal.CodigoEquipo
        AND esp.CodigoRegla = cal.CodigoRegla
WHERE esp.CodigoEquipo IS NULL OR cal.CodigoEquipo IS NULL
