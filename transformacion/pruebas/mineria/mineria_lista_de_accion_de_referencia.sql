-- Propósito : la lista de acción del turno de referencia a las 14:00 es la firmada, C10.
-- Entradas  : mineria_hecho_accion y las dimensiones de turno, hora, equipo y regla.
-- Salidas   : una fila por acción que falta o sobra; sin filas, la prueba pasa.
WITH Firmada (CodigoEquipo, CodigoRegla) AS (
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
    FROM {{ ref('mineria_hecho_accion') }} AS acc
    INNER JOIN {{ ref('mineria_dim_turno') }} AS trn
        ON acc.IdTurno = trn.IdTurno
    INNER JOIN {{ ref('mineria_dim_hora') }} AS hor
        ON acc.IdHora = hor.IdHora
    INNER JOIN {{ ref('mineria_dim_equipo') }} AS eqp
        ON acc.IdEquipo = eqp.IdEquipo
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON acc.IdRegla = reg.IdRegla
    WHERE trn.EsReferencia AND hor.CorteTurnoA = '14:00'
)

SELECT
    frm.CodigoEquipo AS EquipoFirmado
    , frm.CodigoRegla AS ReglaFirmada
    , cal.CodigoEquipo AS EquipoSql
    , cal.CodigoRegla AS ReglaSql
FROM Firmada AS frm
FULL OUTER JOIN Calculada AS cal
    ON
        frm.CodigoEquipo = cal.CodigoEquipo
        AND frm.CodigoRegla = cal.CodigoRegla
WHERE frm.CodigoEquipo IS NULL OR cal.CodigoEquipo IS NULL
