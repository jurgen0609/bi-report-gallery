-- Propósito : evalúa las reglas de la lista de acción en cada turno y hora de corte.
-- Entradas  : mineria_hecho_estado_corte, mineria_hecho_ciclo y las dimensiones de regla, causa, equipo y destino.
-- Salidas   : gold/mineria/hecho_accion.parquet; una fila por turno, hora de corte, equipo y regla que se cumple.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_accion.parquet',
    options={'compression': 'zstd'}
) }}

WITH Estado AS (
    SELECT
        esc.IdTurno
        , esc.IdHora
        , esc.IdEquipo
        , esc.Lugar
        , esc.FechaHoraCorte
        , esc.MinutosEnEstado
        , esc.FechaHoraFinPrevisto
        , cau.NombreCausa
    FROM {{ ref('mineria_hecho_estado_corte') }} AS esc
    INNER JOIN {{ ref('mineria_dim_causa') }} AS cau
        ON esc.IdCausa = cau.IdCausa
)

, DetenidoSinCausa AS (
    SELECT
        est.IdTurno
        , est.IdHora
        , est.IdEquipo
        , reg.IdRegla
        , est.MinutosEnEstado AS Minutos
    FROM Estado AS est
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON
            reg.CodigoRegla = 'A1'
            AND est.MinutosEnEstado >= reg.UmbralMinutos
    WHERE est.NombreCausa = 'Detenido sin causa'
)

, Cola AS (
    SELECT
        IdTurno
        , IdHora
        , Lugar
        , COUNT(*) AS Camiones
        , MAX(MinutosEnEstado) AS Minutos
    FROM Estado
    WHERE NombreCausa = 'Cola en pala'
    GROUP BY IdTurno, IdHora, Lugar
)

, ColaLarga AS (
    SELECT
        col.IdTurno
        , col.IdHora
        , eqp.IdEquipo
        , reg.IdRegla
        , col.Minutos
        , col.Camiones
    FROM Cola AS col
    INNER JOIN {{ ref('mineria_dim_equipo') }} AS eqp
        ON col.Lugar = 'Frente ' || eqp.CodigoEquipo
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON
            reg.CodigoRegla = 'A2'
            AND col.Camiones >= reg.UmbralCamiones
            AND col.Minutos >= reg.UmbralMinutos
)

, Corte AS (
    SELECT DISTINCT
        IdTurno
        , IdHora
        , FechaHoraCorte
    FROM Estado
)

-- Acarreos que terminan en la hora anterior al corte.
, Acarreo AS (
    SELECT
        cor.IdTurno
        , cor.IdHora
        , cic.IdEquipo
        , SUM(cic.MinutosAcarreo) AS Minutos
        , SUM(des.AcarreoEstandarMinutos) AS Estandar
    FROM Corte AS cor
    INNER JOIN {{ ref('mineria_hecho_ciclo') }} AS cic
        ON
            cor.IdTurno = cic.IdTurno
            AND cor.FechaHoraCorte - INTERVAL 60 MINUTE <= cic.FechaHoraLlegadaDestino
            AND cor.FechaHoraCorte > cic.FechaHoraLlegadaDestino
    INNER JOIN {{ ref('mineria_dim_destino') }} AS des
        ON cic.IdDestino = des.IdDestino
    GROUP BY cor.IdTurno, cor.IdHora, cic.IdEquipo
)

, AcarreoLento AS (
    SELECT
        aca.IdTurno
        , aca.IdHora
        , aca.IdEquipo
        , reg.IdRegla
        , CAST(ROUND((aca.Minutos / aca.Estandar - 1) * 100, 1) AS DECIMAL(5, 1)) AS DesvioAcarreoPct
    FROM Acarreo AS aca
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON
            reg.CodigoRegla = 'A3'
            AND aca.Minutos * 100 >= aca.Estandar * (100 + reg.UmbralPorcentaje)
)

, EventoPorTerminar AS (
    SELECT
        est.IdTurno
        , est.IdHora
        , est.IdEquipo
        , reg.IdRegla
        , CAST(DATE_DIFF('second', est.FechaHoraCorte, est.FechaHoraFinPrevisto) / 60 AS DECIMAL(5, 1)) AS Minutos
        , est.FechaHoraFinPrevisto
    FROM Estado AS est
    INNER JOIN {{ ref('mineria_dim_regla') }} AS reg
        ON
            reg.CodigoRegla = 'A4'
            AND DATE_DIFF('second', est.FechaHoraCorte, est.FechaHoraFinPrevisto) <= reg.UmbralMinutos * 60
    WHERE est.FechaHoraFinPrevisto > est.FechaHoraCorte
)

, Accion AS (
    SELECT
        IdTurno
        , IdHora
        , IdEquipo
        , IdRegla
        , Minutos
        , NULL AS Camiones
        , NULL AS DesvioAcarreoPct
        , NULL AS FechaHoraFinPrevisto
    FROM DetenidoSinCausa
    UNION ALL
    SELECT
        IdTurno
        , IdHora
        , IdEquipo
        , IdRegla
        , Minutos
        , Camiones
        , NULL AS DesvioAcarreoPct
        , NULL AS FechaHoraFinPrevisto
    FROM ColaLarga
    UNION ALL
    SELECT
        IdTurno
        , IdHora
        , IdEquipo
        , IdRegla
        , NULL AS Minutos
        , NULL AS Camiones
        , DesvioAcarreoPct
        , NULL AS FechaHoraFinPrevisto
    FROM AcarreoLento
    UNION ALL
    SELECT
        IdTurno
        , IdHora
        , IdEquipo
        , IdRegla
        , Minutos
        , NULL AS Camiones
        , NULL AS DesvioAcarreoPct
        , FechaHoraFinPrevisto
    FROM EventoPorTerminar
)

SELECT
    IdTurno
    , IdHora
    , IdEquipo
    , IdRegla
    , CAST(Minutos AS DECIMAL(5, 1)) AS Minutos
    , CAST(Camiones AS TINYINT) AS Camiones
    , CAST(DesvioAcarreoPct AS DECIMAL(5, 1)) AS DesvioAcarreoPct
    , CAST(FechaHoraFinPrevisto AS TIMESTAMP) AS FechaHoraFinPrevisto
FROM Accion
ORDER BY IdTurno, IdHora, IdEquipo, IdRegla
