-- Propósito : calcula en SQL las cifras de control C10 a C14 de Comercial.
-- Entradas  : los marts del embudo y banca_tasas_embudo.
-- Salidas   : la vista banca_cifras_embudo; una fila por cifra.
WITH Conteo AS (
    SELECT
        COUNT(*) AS Ingresadas
        , COUNT(*) FILTER (WHERE IdFechaIngreso <= 20241231) AS IngresadasPrevias
        , COUNT(IdFechaDecision) AS Decididas
        , COUNT(*) FILTER (WHERE Estado = 'Desembolsada') AS Desembolsadas
        , SUM(MontoSolicitado) FILTER (WHERE Estado = 'Desembolsada') AS MontoDesembolsadas
        , COUNT(*) FILTER (WHERE Estado = 'Aprobada sin desembolso') AS SinDesembolso
        , COUNT(*) FILTER (WHERE Estado = 'Aprobada por desembolsar al corte') AS PorDesembolsar
        , COUNT(*) FILTER (WHERE Estado = 'Rechazada') AS Rechazadas
        , COUNT(*) FILTER (WHERE Estado = 'Desistida en evaluación') AS Desistidas
        , COUNT(*) FILTER (WHERE Estado = 'En evaluación al corte') AS EnEvaluacion
    FROM {{ ref('banca_hecho_solicitud') }}
)

, Diario AS (
    SELECT
        SUM(MontoSolicitado) AS MontoSolicitado
        , SUM(DiasRespuestaTotal) AS DiasRespuesta
        , SUM(DecididasEnEstandar) AS DecididasEnEstandar
    FROM {{ ref('banca_hecho_solicitud_dia') }}
)

, DiaHabil AS (
    SELECT IdFecha
    FROM {{ ref('banca_dim_fecha') }}
    WHERE EsDiaHabil
)

, FechaInvalida AS (
    SELECT sol.IdSolicitud
    FROM {{ ref('banca_hecho_solicitud') }} AS sol
    LEFT JOIN DiaHabil AS ing
        ON sol.IdFechaIngreso = ing.IdFecha
    LEFT JOIN DiaHabil AS dcs
        ON sol.IdFechaDecision = dcs.IdFecha
    LEFT JOIN DiaHabil AS des
        ON sol.IdFechaDesembolso = des.IdFecha
    WHERE
        ing.IdFecha IS NULL
        OR sol.IdFechaIngreso > 20260930
        OR (sol.IdFechaDecision IS NOT NULL AND dcs.IdFecha IS NULL)
        OR sol.IdFechaDecision < sol.IdFechaIngreso
        OR sol.IdFechaDecision > 20260930
        OR (sol.IdFechaDesembolso IS NOT NULL AND des.IdFecha IS NULL)
        OR sol.IdFechaDesembolso < sol.IdFechaDecision
        OR sol.IdFechaDesembolso > 20260930
)

, Cifra AS (
    SELECT
        'c10_desembolsadas_filas' AS Codigo
        , Desembolsadas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c10_desembolsadas_monto' AS Codigo
        , MontoDesembolsadas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_ingresadas' AS Codigo
        , Ingresadas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_ingresadas_diciembre_2024' AS Codigo
        , IngresadasPrevias AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_decididas' AS Codigo
        , Decididas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_desembolsadas' AS Codigo
        , Desembolsadas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_aprobadas_sin_desembolso' AS Codigo
        , SinDesembolso AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_aprobadas_por_desembolsar' AS Codigo
        , PorDesembolsar AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_rechazadas' AS Codigo
        , Rechazadas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_desistidas' AS Codigo
        , Desistidas AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c11_en_evaluacion' AS Codigo
        , EnEvaluacion AS Valor
    FROM Conteo
    UNION ALL
    SELECT
        'c12_monto_solicitado' AS Codigo
        , MontoSolicitado AS Valor
    FROM Diario
    UNION ALL
    SELECT
        'c12_dias_respuesta' AS Codigo
        , DiasRespuesta AS Valor
    FROM Diario
    UNION ALL
    SELECT
        'c12_decididas_en_estandar' AS Codigo
        , DecididasEnEstandar AS Valor
    FROM Diario
    UNION ALL
    SELECT
        'c14_fechas_invalidas' AS Codigo
        , COUNT(*) AS Valor
    FROM FechaInvalida
    UNION ALL
    SELECT
        'c13_' || LOWER(prd.NombreProducto) || '_' || tas.Periodo || '_aprobacion_pct' AS Codigo
        , ROUND(ROUND(tas.AprobacionPct, 6), 2) AS Valor
    FROM {{ ref('banca_tasas_embudo') }} AS tas
    INNER JOIN {{ ref('banca_dim_producto') }} AS prd
        ON tas.IdProducto = prd.IdProducto
    UNION ALL
    SELECT
        'c13_' || LOWER(prd.NombreProducto) || '_' || tas.Periodo || '_desistimiento_pct' AS Codigo
        , ROUND(ROUND(tas.DesistimientoPct, 6), 2) AS Valor
    FROM {{ ref('banca_tasas_embudo') }} AS tas
    INNER JOIN {{ ref('banca_dim_producto') }} AS prd
        ON tas.IdProducto = prd.IdProducto
    UNION ALL
    SELECT
        'c13_' || LOWER(prd.NombreProducto) || '_' || tas.Periodo || '_conversion_pct' AS Codigo
        , ROUND(ROUND(tas.ConversionPct, 6), 2) AS Valor
    FROM {{ ref('banca_tasas_embudo') }} AS tas
    INNER JOIN {{ ref('banca_dim_producto') }} AS prd
        ON tas.IdProducto = prd.IdProducto
    UNION ALL
    SELECT
        'c13_' || LOWER(prd.NombreProducto) || '_' || tas.Periodo || '_en_estandar_pct' AS Codigo
        , ROUND(ROUND(tas.EnEstandarPct, 6), 2) AS Valor
    FROM {{ ref('banca_tasas_embudo') }} AS tas
    INNER JOIN {{ ref('banca_dim_producto') }} AS prd
        ON tas.IdProducto = prd.IdProducto
)

SELECT
    Codigo
    , CAST(Valor AS DECIMAL(38, 6)) AS Valor
FROM Cifra
