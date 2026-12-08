-- Propósito : entrega el estado de cada equipo en cada hora de corte y el plan al corte de cada camión.
-- Entradas  : mineria_hecho_estado, mineria_hecho_plan_hora y las dimensiones de turno, hora, equipo y causa.
-- Salidas   : gold/mineria/hecho_estado_corte.parquet; una fila por turno, hora de corte y equipo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_estado_corte.parquet',
    options={'compression': 'zstd'}
) }}

WITH Corte AS (
    SELECT
        trn.IdTurno
        , hor.IdHora
        , trn.FechaHoraInicio + TO_HOURS(hor.IdHora) AS FechaHoraCorte
    FROM {{ ref('mineria_dim_turno') }} AS trn
    CROSS JOIN {{ ref('mineria_dim_hora') }} AS hor
)

-- Un camión con mantenimiento programado el turno entero no está programado y no recibe plan.
, SinProgramar AS (
    SELECT
        est.IdTurno
        , est.IdEquipo
    FROM {{ ref('mineria_hecho_estado') }} AS est
    INNER JOIN {{ ref('mineria_dim_causa') }} AS cau
        ON est.IdCausa = cau.IdCausa
    INNER JOIN {{ ref('mineria_dim_turno') }} AS trn
        ON est.IdTurno = trn.IdTurno
    WHERE cau.NombreCausa = 'Mantenimiento programado'
    GROUP BY est.IdTurno, est.IdEquipo, trn.FechaHoraInicio, trn.FechaHoraFin
    HAVING SUM(est.Minutos) = DATE_DIFF('minute', trn.FechaHoraInicio, trn.FechaHoraFin)
)

, Programado AS (
    SELECT
        trn.IdTurno
        , eqp.IdEquipo
    FROM {{ ref('mineria_dim_turno') }} AS trn
    CROSS JOIN {{ ref('mineria_dim_equipo') }} AS eqp
    LEFT JOIN SinProgramar AS sin
        ON
            trn.IdTurno = sin.IdTurno
            AND eqp.IdEquipo = sin.IdEquipo
    WHERE
        eqp.Tipo = 'Camión'
        AND sin.IdEquipo IS NULL
)

, PlanCorte AS (
    SELECT
        cor.IdTurno
        , cor.IdHora
        , SUM(pln.Toneladas) AS Toneladas
    FROM Corte AS cor
    INNER JOIN {{ ref('mineria_hecho_plan_hora') }} AS pln
        ON
            cor.IdTurno = pln.IdTurno
            AND cor.IdHora >= pln.IdHora
    GROUP BY cor.IdTurno, cor.IdHora
)

, PlanCamion AS (
    SELECT
        plc.IdTurno
        , plc.IdHora
        , CAST(ROUND(ANY_VALUE(plc.Toneladas) / COUNT(*)) AS INTEGER) AS Toneladas
    FROM PlanCorte AS plc
    INNER JOIN Programado AS prg
        ON plc.IdTurno = prg.IdTurno
    GROUP BY plc.IdTurno, plc.IdHora
)

-- El estado en el corte es el del intervalo que llega hasta ese instante.
SELECT
    cor.IdTurno
    , cor.IdHora
    , est.IdEquipo
    , est.IdCategoria
    , est.IdCausa
    , est.Lugar
    , cor.FechaHoraCorte
    , est.FechaHoraInicio AS FechaHoraInicioEstado
    , CAST(DATE_DIFF('second', est.FechaHoraInicio, cor.FechaHoraCorte) / 60 AS DECIMAL(5, 1)) AS MinutosEnEstado
    , est.FechaHoraFinPrevisto
    , CASE WHEN prg.IdEquipo IS NOT NULL THEN plc.Toneladas END AS PlanCorteCamionT
FROM Corte AS cor
INNER JOIN {{ ref('mineria_hecho_estado') }} AS est
    ON
        cor.IdTurno = est.IdTurno
        AND cor.FechaHoraCorte > est.FechaHoraInicio
        AND cor.FechaHoraCorte <= est.FechaHoraFin
INNER JOIN PlanCamion AS plc
    ON
        cor.IdTurno = plc.IdTurno
        AND cor.IdHora = plc.IdHora
LEFT JOIN Programado AS prg
    ON
        est.IdTurno = prg.IdTurno
        AND est.IdEquipo = prg.IdEquipo
ORDER BY cor.IdTurno, cor.IdHora, est.IdEquipo
