-- Propósito : calcula las cifras del turno de referencia en cada hora de corte: toneladas contra el plan, ritmo
--             requerido, mejor hora cerrada, tiempos de GMG de los camiones, espera en cola y acciones.
-- Entradas  : las vistas de minería de galeria.duckdb: turno, hora, equipo, categoría, causa, ciclos, plan por hora,
--             tiempos por hora, estado al corte y acciones.
-- Salidas   : una fila por hora de corte del turno de referencia (12 filas). Toneladas métricas secas, t/h, % y
--             minutos. Nada de lo que pasa después del corte entra en la fila de ese corte.
WITH Referencia AS (
    SELECT
        IdTurno
        , Letra
        , FechaHoraInicio
    FROM mineria_dim_turno
    WHERE EsReferencia
)

, HorasTurno AS (
    SELECT MAX(IdHora) AS Horas
    FROM mineria_dim_hora
)

, Hora AS (
    SELECT
        hor.IdHora
        , CASE tre.Letra WHEN 'A' THEN hor.HoraTurnoA ELSE hor.HoraTurnoB END AS HoraInicio
        , CASE tre.Letra WHEN 'A' THEN hor.CorteTurnoA ELSE hor.CorteTurnoB END AS HoraCorte
        , tre.FechaHoraInicio + TO_HOURS(hor.IdHora) AS FechaHoraCorte
    FROM mineria_dim_hora AS hor
    CROSS JOIN Referencia AS tre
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

, Produccion AS (
    SELECT
        hor.IdHora
        , hor.HoraInicio
        , hor.HoraCorte
        , hor.FechaHoraCorte
        , pln.PlanT
        , COALESCE(rea.RealT, 0) AS RealT
    FROM Hora AS hor
    INNER JOIN PlanHora AS pln
        ON hor.IdHora = pln.IdHora
    LEFT JOIN RealHora AS rea
        ON hor.IdHora = rea.IdHora
)

-- La mejor hora se busca solo entre las horas cerradas antes del corte.
, Acumulado AS (
    SELECT
        IdHora
        , HoraCorte
        , FechaHoraCorte
        , SUM(RealT) OVER HastaElCorte AS RealCorteT
        , SUM(PlanT) OVER HastaElCorte AS PlanCorteT
        , SUM(PlanT) OVER () AS PlanTurnoT
        , MAX(RealT) OVER HastaElCorte AS MejorHoraT
        , ARG_MAX(HoraInicio, RealT) OVER HastaElCorte AS MejorHoraInicio
        , ARG_MAX(HoraCorte, RealT) OVER HastaElCorte AS MejorHoraFin
    FROM Produccion
    WINDOW HastaElCorte AS (ORDER BY IdHora ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
)

, TiempoHora AS (
    SELECT
        tie.IdTurno
        , tie.IdHora
        , SUM(tie.Minutos) FILTER (WHERE cat.EsProgramado) AS ProgramadoMin
        , SUM(tie.Minutos) FILTER (WHERE cat.EsDisponible) AS DisponibleMin
        , SUM(tie.Minutos) FILTER (WHERE cat.EsOperativo) AS OperativoMin
        , SUM(tie.Minutos) FILTER (WHERE cat.EsTrabajo) AS TrabajoMin
    FROM mineria_hecho_tiempo_hora AS tie
    INNER JOIN mineria_dim_equipo AS equ
        ON tie.IdEquipo = equ.IdEquipo
    INNER JOIN mineria_dim_categoria AS cat
        ON tie.IdCategoria = cat.IdCategoria
    WHERE equ.Tipo = 'Camión'
    GROUP BY tie.IdTurno, tie.IdHora
)

, TiempoCorte AS (
    SELECT
        IdTurno
        , IdHora
        , SUM(ProgramadoMin) OVER HastaElCorte AS ProgramadoMin
        , SUM(DisponibleMin) OVER HastaElCorte AS DisponibleMin
        , SUM(OperativoMin) OVER HastaElCorte AS OperativoMin
        , SUM(TrabajoMin) OVER HastaElCorte AS TrabajoMin
    FROM TiempoHora
    WINDOW HastaElCorte AS (
        PARTITION BY IdTurno ORDER BY IdHora ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    )
)

-- La referencia son los demás turnos de la misma letra al mismo corte, como cociente de sumas.
, Tiempo AS (
    SELECT
        tco.IdHora
        , 100 * SUM(tco.DisponibleMin) FILTER (WHERE tur.EsReferencia)
        / SUM(tco.ProgramadoMin) FILTER (WHERE tur.EsReferencia) AS DisponibilidadPct
        , 100 * SUM(tco.OperativoMin) FILTER (WHERE tur.EsReferencia)
        / SUM(tco.DisponibleMin) FILTER (WHERE tur.EsReferencia) AS UsoPct
        , 100 * SUM(tco.TrabajoMin) FILTER (WHERE tur.EsReferencia)
        / SUM(tco.OperativoMin) FILTER (WHERE tur.EsReferencia) AS EficienciaPct
        , 100 * SUM(tco.DisponibleMin) FILTER (WHERE NOT tur.EsReferencia)
        / SUM(tco.ProgramadoMin) FILTER (WHERE NOT tur.EsReferencia) AS DisponibilidadMismaLetraPct
        , 100 * SUM(tco.OperativoMin) FILTER (WHERE NOT tur.EsReferencia)
        / SUM(tco.DisponibleMin) FILTER (WHERE NOT tur.EsReferencia) AS UsoMismaLetraPct
    FROM TiempoCorte AS tco
    INNER JOIN mineria_dim_turno AS tur
        ON tco.IdTurno = tur.IdTurno
    INNER JOIN Referencia AS tre
        ON tur.Letra = tre.Letra
    GROUP BY tco.IdHora
)

, EsperaCorte AS (
    SELECT
        est.IdHora
        , MAX(est.MinutosEnEstado) AS EsperaMayorMin
        , ARG_MAX(est.Lugar, est.MinutosEnEstado) AS LugarEsperaMayor
    FROM mineria_hecho_estado_corte AS est
    INNER JOIN Referencia AS tre
        ON est.IdTurno = tre.IdTurno
    INNER JOIN mineria_dim_causa AS cau
        ON est.IdCausa = cau.IdCausa
    WHERE cau.NombreCausa = 'Cola en pala'
    GROUP BY est.IdHora
)

-- La espera media de la última hora toma los ciclos que empiezan a cargar en la hora anterior al corte.
, EsperaUltimaHora AS (
    SELECT
        hor.IdHora
        , AVG(cic.MinutosColaPala) AS EsperaMediaUltimaHoraMin
        , COUNT(*) AS CiclosUltimaHora
    FROM Hora AS hor
    CROSS JOIN Referencia AS tre
    INNER JOIN mineria_hecho_ciclo AS cic
        ON
            tre.IdTurno = cic.IdTurno
            AND hor.FechaHoraCorte - TO_HOURS(1) <= cic.FechaHoraInicioCarga
            AND hor.FechaHoraCorte > cic.FechaHoraInicioCarga
    GROUP BY hor.IdHora
)

, Accion AS (
    SELECT
        acc.IdHora
        , COUNT(*) AS Acciones
    FROM mineria_hecho_accion AS acc
    INNER JOIN Referencia AS tre
        ON acc.IdTurno = tre.IdTurno
    GROUP BY acc.IdHora
)

SELECT
    acu.IdHora
    , acu.HoraCorte
    , acu.RealCorteT
    , acu.PlanCorteT
    , acu.PlanTurnoT
    , acu.MejorHoraT
    , acu.MejorHoraInicio
    , acu.MejorHoraFin
    , tie.DisponibilidadPct
    , tie.UsoPct
    , tie.EficienciaPct
    , tie.DisponibilidadMismaLetraPct
    , tie.UsoMismaLetraPct
    , esp.EsperaMayorMin
    , esp.LugarEsperaMayor
    , ulh.EsperaMediaUltimaHoraMin
    , acu.RealCorteT - acu.PlanCorteT AS DesvioT
    , 100 * (acu.RealCorteT - acu.PlanCorteT) / acu.PlanCorteT AS DesvioPct
    , hrs.Horas - acu.IdHora AS HorasRestantes
    , CASE
        WHEN acu.IdHora < hrs.Horas THEN (acu.PlanTurnoT - acu.RealCorteT) / (hrs.Horas - acu.IdHora)
    END AS RitmoRequeridoTph
    , COALESCE(ulh.CiclosUltimaHora, 0) AS CiclosUltimaHora
    , COALESCE(acc.Acciones, 0) AS Acciones
FROM Acumulado AS acu
CROSS JOIN HorasTurno AS hrs
INNER JOIN Tiempo AS tie
    ON acu.IdHora = tie.IdHora
LEFT JOIN EsperaCorte AS esp
    ON acu.IdHora = esp.IdHora
LEFT JOIN EsperaUltimaHora AS ulh
    ON acu.IdHora = ulh.IdHora
LEFT JOIN Accion AS acc
    ON acu.IdHora = acc.IdHora
ORDER BY acu.IdHora
