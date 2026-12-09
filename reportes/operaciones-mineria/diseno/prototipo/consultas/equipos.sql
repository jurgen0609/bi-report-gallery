-- Propósito : arma la tabla de equipos del turno de referencia en cada hora de corte: estado en el minuto del
--             corte, toneladas contra su plan al corte, ciclo medio y prioridad de su acción.
-- Entradas  : las vistas de minería de galeria.duckdb: turno, hora, equipo, causa, regla, ciclos, plan por hora,
--             estado al corte y acciones.
-- Salidas   : una fila por hora de corte y equipo (12 × 28 filas). El plan al corte de una pala sale del plan
--             horario; el de un camión, de hecho_estado_corte (sección 7 de la spec). Toneladas métricas secas.
WITH Referencia AS (
    SELECT IdTurno
    FROM mineria_dim_turno
    WHERE EsReferencia
)

-- Un camión suma las toneladas que descarga; una pala, las que carga y llegan a destino.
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

, PlanPala AS (
    SELECT
        pln.IdPala AS IdEquipo
        , pln.IdHora
        , pln.Toneladas
    FROM mineria_hecho_plan_hora AS pln
    INNER JOIN Referencia AS tre
        ON pln.IdTurno = tre.IdTurno
)

, ToneladasHora AS (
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
)

, PorHora AS (
    SELECT
        toh.IdEquipo
        , toh.IdHora
        , toh.ToneladasT
        , ppa.Toneladas AS PlanPalaT
    FROM ToneladasHora AS toh
    LEFT JOIN PlanPala AS ppa
        ON
            toh.IdEquipo = ppa.IdEquipo
            AND toh.IdHora = ppa.IdHora
)

, Acumulado AS (
    SELECT
        IdEquipo
        , IdHora
        , SUM(ToneladasT) OVER HastaElCorte AS ToneladasCorteT
        , SUM(PlanPalaT) OVER HastaElCorte AS PlanCortePalaT
    FROM PorHora
    WINDOW HastaElCorte AS (
        PARTITION BY IdEquipo ORDER BY IdHora ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )
)

-- Una vuelta está completa cuando el camión llega a la pala siguiente; solo cuentan las completas antes del corte.
, Vuelta AS (
    SELECT
        cic.IdEquipo
        , cic.MinutosRetorno
        , cic.MinutosColaPala + cic.MinutosCarga + cic.MinutosAcarreo + cic.MinutosColaDestino
        + cic.MinutosDescarga + cic.MinutosRetorno AS MinutosCiclo
        , LEAD(cic.FechaHoraLlegadaPala) OVER (
            PARTITION BY cic.IdEquipo ORDER BY cic.FechaHoraLlegadaPala
        ) AS FechaHoraFinVuelta
    FROM mineria_hecho_ciclo AS cic
    INNER JOIN Referencia AS tre
        ON cic.IdTurno = tre.IdTurno
)

, CicloMedio AS (
    SELECT
        est.IdHora
        , vue.IdEquipo
        , AVG(vue.MinutosCiclo) AS CicloMedioMin
        , COUNT(*) AS Vueltas
    FROM Vuelta AS vue
    INNER JOIN mineria_hecho_estado_corte AS est
        ON
            vue.IdEquipo = est.IdEquipo
            AND vue.FechaHoraFinVuelta <= est.FechaHoraCorte
    INNER JOIN Referencia AS tre
        ON est.IdTurno = tre.IdTurno
    WHERE vue.MinutosRetorno IS NOT NULL
    GROUP BY est.IdHora, vue.IdEquipo
)

, Accion AS (
    SELECT
        acc.IdHora
        , acc.IdEquipo
        , MIN(rgl.Prioridad) AS Prioridad
        , STRING_AGG(rgl.CodigoRegla, ', ' ORDER BY rgl.CodigoRegla) AS Reglas
    FROM mineria_hecho_accion AS acc
    INNER JOIN Referencia AS tre
        ON acc.IdTurno = tre.IdTurno
    INNER JOIN mineria_dim_regla AS rgl
        ON acc.IdRegla = rgl.IdRegla
    GROUP BY acc.IdHora, acc.IdEquipo
)

SELECT
    est.IdHora
    , equ.IdEquipo
    , equ.CodigoEquipo
    , equ.Tipo
    , equ.Material
    , cau.NombreCausa AS Estado
    , est.Lugar
    , est.MinutosEnEstado
    , acu.ToneladasCorteT
    , cme.CicloMedioMin
    , acc.Prioridad
    , acc.Reglas
    , STRFTIME(est.FechaHoraInicioEstado, '%H:%M') AS HoraInicioEstado
    , COALESCE(acu.PlanCortePalaT, est.PlanCorteCamionT) AS PlanCorteT
    , acu.ToneladasCorteT - COALESCE(acu.PlanCortePalaT, est.PlanCorteCamionT) AS DesvioT
    , COALESCE(cme.Vueltas, 0) AS Vueltas
FROM mineria_hecho_estado_corte AS est
INNER JOIN Referencia AS tre
    ON est.IdTurno = tre.IdTurno
INNER JOIN mineria_dim_equipo AS equ
    ON est.IdEquipo = equ.IdEquipo
INNER JOIN mineria_dim_causa AS cau
    ON est.IdCausa = cau.IdCausa
INNER JOIN Acumulado AS acu
    ON
        est.IdEquipo = acu.IdEquipo
        AND est.IdHora = acu.IdHora
LEFT JOIN CicloMedio AS cme
    ON
        est.IdEquipo = cme.IdEquipo
        AND est.IdHora = cme.IdHora
LEFT JOIN Accion AS acc
    ON
        est.IdEquipo = acc.IdEquipo
        AND est.IdHora = acc.IdHora
ORDER BY est.IdHora, equ.IdEquipo
