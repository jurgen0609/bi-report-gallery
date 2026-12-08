-- Propósito : calcula en SQL las cifras de control C1 a C13 de minería.
-- Entradas  : los marts de minería.
-- Salidas   : la vista mineria_cifras; una fila por cifra.
WITH Referencia AS (
    SELECT
        IdTurno
        , FechaHoraInicio
        , FechaHoraFin
    FROM {{ ref('mineria_dim_turno') }}
    WHERE EsReferencia
)

-- El turno de referencia es de día y se lee con corte a las 14:00.
, Corte AS (
    SELECT
        rfr.IdTurno
        , hor.IdHora
        , rfr.FechaHoraInicio + TO_HOURS(hor.IdHora) AS FechaHoraCorte
        , DATE_DIFF('minute', rfr.FechaHoraInicio + TO_HOURS(hor.IdHora), rfr.FechaHoraFin) / 60 AS HorasRestantes
    FROM Referencia AS rfr
    CROSS JOIN {{ ref('mineria_dim_hora') }} AS hor
    WHERE hor.CorteTurnoA = '14:00'
)

, Pala AS (
    SELECT
        IdEquipo
        , LOWER(REPLACE(CodigoEquipo, '-', '')) AS Sufijo
    FROM {{ ref('mineria_dim_equipo') }}
    WHERE Tipo = 'Pala'
)

, PlanPala AS (
    SELECT
        pal.Sufijo
        , SUM(pln.Toneladas) AS Turno
        , SUM(pln.Toneladas) FILTER (WHERE pln.IdHora <= cor.IdHora) AS AlCorte
    FROM {{ ref('mineria_hecho_plan_hora') }} AS pln
    INNER JOIN Corte AS cor
        ON pln.IdTurno = cor.IdTurno
    INNER JOIN Pala AS pal
        ON pln.IdPala = pal.IdEquipo
    GROUP BY pal.Sufijo
)

, PlanTurno AS (
    SELECT SUM(Turno) AS Toneladas
    FROM PlanPala
)

, EquipoTurno AS (
    SELECT
        IdTurno
        , IdEquipo
        , SUM(Minutos) AS Minutos
    FROM {{ ref('mineria_hecho_tiempo_hora') }}
    GROUP BY IdTurno, IdEquipo
)

, Calendario AS (
    SELECT
        SUM(eqt.Minutos) AS Periodo
        , MIN(eqt.Minutos) AS Menor
        , MAX(eqt.Minutos) AS Mayor
        , COUNT(*) FILTER (
            WHERE eqt.Minutos <> DATE_DIFF('minute', trn.FechaHoraInicio, trn.FechaHoraFin)
        ) AS Incompletos
    FROM EquipoTurno AS eqt
    INNER JOIN {{ ref('mineria_dim_turno') }} AS trn
        ON eqt.IdTurno = trn.IdTurno
)

, CicloReferencia AS (
    SELECT
        cic.IdPala
        , cic.IdDestino
        , cic.Toneladas
    FROM {{ ref('mineria_hecho_ciclo') }} AS cic
    INNER JOIN Referencia AS rfr
        ON cic.IdTurno = rfr.IdTurno
)

, EventoReferencia AS (
    SELECT
        cau.NombreCausa
        , eqp.CodigoEquipo
        , DATE_DIFF('second', est.FechaHoraInicio, est.FechaHoraFin) / 60 AS Minutos
        , GREATEST(
            DATE_DIFF('second', est.FechaHoraInicio, LEAST(est.FechaHoraFin, cor.FechaHoraCorte)), 0
        ) / 60 AS MinutosAlCorte
    FROM {{ ref('mineria_hecho_estado') }} AS est
    INNER JOIN Corte AS cor
        ON est.IdTurno = cor.IdTurno
    INNER JOIN {{ ref('mineria_dim_causa') }} AS cau
        ON est.IdCausa = cau.IdCausa
    INNER JOIN {{ ref('mineria_dim_equipo') }} AS eqp
        ON est.IdEquipo = eqp.IdEquipo
)

, Evento AS (
    SELECT
        SUM(Minutos) FILTER (WHERE NombreCausa = 'Voladura') AS Voladura
        , SUM(MinutosAlCorte) FILTER (
            WHERE NombreCausa = 'Detenido sin causa' AND CodigoEquipo = 'C-14'
        ) AS Detencion
        , SUM(MinutosAlCorte) FILTER (
            WHERE NombreCausa = 'Cambio de frente' AND CodigoEquipo = 'P-04'
        ) AS CambioFrente
        , SUM(Minutos) FILTER (
            WHERE NombreCausa = 'Limpieza de frente' AND CodigoEquipo = 'P-03'
        ) AS Limpieza
        , SUM(Minutos) FILTER (
            WHERE NombreCausa = 'Mantenimiento programado' AND CodigoEquipo = 'C-19'
        ) AS Mantenimiento
        , SUM(Minutos) FILTER (WHERE NombreCausa = 'Refrigerio') AS Refrigerio
    FROM EventoReferencia
)

, TiempoCamion AS (
    SELECT
        tmp.IdTurno
        , tmp.IdHora
        , tmp.Minutos
        , cat.EsProgramado
        , cat.EsDisponible
        , cat.EsOperativo
    FROM {{ ref('mineria_hecho_tiempo_hora') }} AS tmp
    INNER JOIN {{ ref('mineria_dim_equipo') }} AS eqp
        ON tmp.IdEquipo = eqp.IdEquipo
    INNER JOIN {{ ref('mineria_dim_categoria') }} AS cat
        ON tmp.IdCategoria = cat.IdCategoria
    WHERE eqp.Tipo = 'Camión'
)

, FlotaCorte AS (
    SELECT
        SUM(tcm.Minutos) FILTER (WHERE tcm.EsProgramado) AS Programado
        , SUM(tcm.Minutos) FILTER (WHERE tcm.EsDisponible) AS Disponible
        , SUM(tcm.Minutos) FILTER (WHERE tcm.EsOperativo) AS Operativo
    FROM TiempoCamion AS tcm
    INNER JOIN Corte AS cor
        ON
            tcm.IdTurno = cor.IdTurno
            AND tcm.IdHora <= cor.IdHora
)

, FlotaPeriodo AS (
    SELECT
        SUM(tcm.Minutos) FILTER (WHERE tcm.EsProgramado) AS Programado
        , SUM(tcm.Minutos) FILTER (WHERE tcm.EsDisponible) AS Disponible
        , SUM(tcm.Minutos) FILTER (WHERE tcm.EsOperativo) AS Operativo
    FROM TiempoCamion AS tcm
    LEFT JOIN Referencia AS rfr
        ON tcm.IdTurno = rfr.IdTurno
    WHERE rfr.IdTurno IS NULL
)

, Accion AS (
    SELECT
        reg.CodigoRegla
        , acc.IdEquipo
        , acc.Camiones
        , acc.Minutos
        , acc.DesvioAcarreoPct
    FROM {{ ref('mineria_hecho_accion') }} AS acc
    INNER JOIN Corte AS cor
        ON
            acc.IdTurno = cor.IdTurno
            AND acc.IdHora = cor.IdHora
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON acc.IdRegla = reg.IdRegla
)

, Lista AS (
    SELECT
        COUNT(*) AS Filas
        , COALESCE(MIN(IdEquipo) FILTER (WHERE CodigoRegla = 'A1'), 0) AS EquipoA1
        , COALESCE(MIN(IdEquipo) FILTER (WHERE CodigoRegla = 'A2'), 0) AS EquipoA2
        , COALESCE(MIN(IdEquipo) FILTER (WHERE CodigoRegla = 'A3'), 0) AS EquipoA3
        , COALESCE(MIN(IdEquipo) FILTER (WHERE CodigoRegla = 'A4'), 0) AS EquipoA4
        , COALESCE(MAX(Camiones) FILTER (WHERE CodigoRegla = 'A2'), 0) AS CamionesA2
        , COALESCE(MAX(Minutos) FILTER (WHERE CodigoRegla = 'A2'), 0) AS EsperaA2
        , COALESCE(MAX(DesvioAcarreoPct) FILTER (WHERE CodigoRegla = 'A3'), 0) AS DesvioA3
    FROM Accion
)

, AlCorte AS (
    SELECT SUM(cic.Toneladas) AS Toneladas
    FROM {{ ref('mineria_hecho_ciclo') }} AS cic
    INNER JOIN Corte AS cor
        ON
            cic.IdTurno = cor.IdTurno
            AND cic.IdHora <= cor.IdHora
)

, SinGuion AS (
    SELECT SUM(cic.Toneladas) AS Toneladas
    FROM {{ ref('mineria_hecho_ciclo') }} AS cic
    LEFT JOIN Referencia AS rfr
        ON cic.IdTurno = rfr.IdTurno
    WHERE rfr.IdTurno IS NULL
)

, PlanSinGuion AS (
    SELECT SUM(pln.Toneladas) AS Toneladas
    FROM {{ ref('mineria_hecho_plan_hora') }} AS pln
    LEFT JOIN Referencia AS rfr
        ON pln.IdTurno = rfr.IdTurno
    WHERE rfr.IdTurno IS NULL
)

, Cifra (Codigo, Valor) AS (
    SELECT
        'c01_plan_turno_t'
        , SUM(Turno)
    FROM PlanPala
    UNION ALL
    SELECT
        'c01_plan_turno_' || Sufijo || '_t'
        , Turno
    FROM PlanPala
    UNION ALL
    SELECT
        'c02_plan_corte_t'
        , SUM(AlCorte)
    FROM PlanPala
    UNION ALL
    SELECT
        'c02_plan_corte_' || Sufijo || '_t'
        , AlCorte
    FROM PlanPala
    UNION ALL
    SELECT
        'c03_calendario_periodo_min'
        , Periodo
    FROM Calendario
    UNION ALL
    SELECT
        'c03_calendario_menor_min'
        , Menor
    FROM Calendario
    UNION ALL
    SELECT
        'c03_calendario_mayor_min'
        , Mayor
    FROM Calendario
    UNION ALL
    SELECT
        'c04_plan_periodo_t'
        , SUM(Toneladas)
    FROM {{ ref('mineria_hecho_plan_hora') }}
    UNION ALL
    SELECT
        'c05_toneladas_periodo_t'
        , SUM(Toneladas)
    FROM {{ ref('mineria_hecho_ciclo') }}
    UNION ALL
    SELECT
        'c05_toneladas_turno_t'
        , SUM(Toneladas)
    FROM CicloReferencia
    UNION ALL
    SELECT
        'c05_toneladas_turno_' || pal.Sufijo || '_t'
        , SUM(cic.Toneladas)
    FROM CicloReferencia AS cic
    INNER JOIN Pala AS pal
        ON cic.IdPala = pal.IdEquipo
    GROUP BY pal.Sufijo
    UNION ALL
    SELECT
        'c05_toneladas_turno_destino' || IdDestino || '_t'
        , SUM(Toneladas)
    FROM CicloReferencia
    GROUP BY IdDestino
    UNION ALL
    SELECT
        'c06_equipos_turno_incompletos'
        , Incompletos
    FROM Calendario
    UNION ALL
    SELECT
        'c07_voladura_min'
        , Voladura
    FROM Evento
    UNION ALL
    SELECT
        'c07_detencion_corte_min'
        , Detencion
    FROM Evento
    UNION ALL
    SELECT
        'c07_cambio_frente_corte_min'
        , CambioFrente
    FROM Evento
    UNION ALL
    SELECT
        'c07_limpieza_min'
        , Limpieza
    FROM Evento
    UNION ALL
    SELECT
        'c07_mantenimiento_min'
        , Mantenimiento
    FROM Evento
    UNION ALL
    SELECT
        'c07_refrigerio_min'
        , Refrigerio
    FROM Evento
    UNION ALL
    SELECT
        'c08_disponibilidad_corte_pct'
        , ROUND(Disponible * 100 / Programado, 2)
    FROM FlotaCorte
    UNION ALL
    SELECT
        'c09_uso_corte_pct'
        , ROUND(Operativo * 100 / Disponible, 2)
    FROM FlotaCorte
    UNION ALL
    SELECT
        'c10_filas'
        , Filas
    FROM Lista
    UNION ALL
    SELECT
        'c10_a1_id_equipo'
        , EquipoA1
    FROM Lista
    UNION ALL
    SELECT
        'c10_a2_id_equipo'
        , EquipoA2
    FROM Lista
    UNION ALL
    SELECT
        'c10_a3_id_equipo'
        , EquipoA3
    FROM Lista
    UNION ALL
    SELECT
        'c10_a4_id_equipo'
        , EquipoA4
    FROM Lista
    UNION ALL
    SELECT
        'c10_a2_camiones_en_cola'
        , CamionesA2
    FROM Lista
    UNION ALL
    SELECT
        'c10_a2_espera_mayor_min'
        , EsperaA2
    FROM Lista
    UNION ALL
    SELECT
        'c10_a3_desvio_pct'
        , DesvioA3
    FROM Lista
    UNION ALL
    SELECT
        'c11_toneladas_corte_t'
        , Toneladas
    FROM AlCorte
    UNION ALL
    SELECT
        'c12_cumplimiento_pct'
        , ROUND(sgn.Toneladas * 100 / psg.Toneladas, 2)
    FROM SinGuion AS sgn
    CROSS JOIN PlanSinGuion AS psg
    UNION ALL
    SELECT
        'c12_disponibilidad_pct'
        , ROUND(Disponible * 100 / Programado, 2)
    FROM FlotaPeriodo
    UNION ALL
    SELECT
        'c12_uso_pct'
        , ROUND(Operativo * 100 / Disponible, 2)
    FROM FlotaPeriodo
    UNION ALL
    SELECT
        'c13_ritmo_requerido_tph'
        , ROUND((plt.Toneladas - alc.Toneladas) / cor.HorasRestantes, 2)
    FROM AlCorte AS alc
    CROSS JOIN Corte AS cor
    CROSS JOIN PlanTurno AS plt
)

SELECT
    Codigo
    , CAST(Valor AS DECIMAL(38, 6)) AS Valor
FROM Cifra
