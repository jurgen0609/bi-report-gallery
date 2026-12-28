-- Propósito : calcula desde el agregado diario de solicitudes las cifras de control C10 a C13, como las
--             calculará el modelo del reporte, para el overlay «Origen y cifras de control».
-- Entradas  : las vistas banca_hecho_solicitud_dia, banca_dim_producto y stg_banca_parametro_solicitud de
--             galeria.duckdb.
-- Salidas   : una fila por cifra, con el código del manifiesto y su valor. C14 pide las fechas de cada
--             solicitud, que el agregado diario no trae: la prueba dbt la cubre.
WITH Estado AS (
    SELECT
        IdFecha
        , IdProducto
        , NumeroSolicitudes
        , MontoSolicitado
        , MontoDesembolsado
        , DiasRespuestaTotal
        , DecididasEnEstandar
        , Estado = 'Desembolsada' AS EsDesembolsada
        , Estado = 'Aprobada sin desembolso' AS EsSinDesembolso
        , Estado = 'Aprobada por desembolsar al corte' AS EsPorDesembolsar
        , Estado = 'Rechazada' AS EsRechazada
        , Estado = 'Desistida en evaluación' AS EsDesistida
        , Estado = 'En evaluación al corte' AS EsEnEvaluacion
    FROM banca_hecho_solicitud_dia
)

, Total AS (
    SELECT
        SUM(NumeroSolicitudes) AS Ingresadas
        , SUM(NumeroSolicitudes) FILTER (WHERE IdFecha <= 20241231) AS IngresadasPrevias
        , SUM(NumeroSolicitudes) FILTER (WHERE EsDesembolsada) AS Desembolsadas
        , SUM(MontoDesembolsado) FILTER (WHERE EsDesembolsada) AS MontoDesembolsadas
        , SUM(NumeroSolicitudes) FILTER (WHERE EsSinDesembolso) AS SinDesembolso
        , SUM(NumeroSolicitudes) FILTER (WHERE EsPorDesembolsar) AS PorDesembolsar
        , SUM(NumeroSolicitudes) FILTER (WHERE EsRechazada) AS Rechazadas
        , SUM(NumeroSolicitudes) FILTER (WHERE EsDesistida) AS Desistidas
        , SUM(NumeroSolicitudes) FILTER (WHERE EsEnEvaluacion) AS EnEvaluacion
        , SUM(MontoSolicitado) AS MontoSolicitado
        , SUM(DiasRespuestaTotal) AS DiasRespuesta
        , SUM(DecididasEnEstandar) AS DecididasEnEstandar
    FROM Estado
)

-- Las cohortes maduras de C13: 2025 completo y 2026 hasta agosto; setiembre no ha madurado al corte. Un
-- estado sin solicitudes en la cohorte cuenta cero, no vacío.
, Cohorte AS (
    SELECT
        est.IdProducto
        , IF(est.IdFecha <= 20251231, '2025', '2026') AS Periodo
        , SUM(est.NumeroSolicitudes) AS Ingresadas
        , COALESCE(SUM(est.NumeroSolicitudes) FILTER (WHERE est.EsDesembolsada), 0) AS Desembolsadas
        , COALESCE(SUM(est.NumeroSolicitudes) FILTER (WHERE est.EsSinDesembolso), 0) AS SinDesembolso
        , COALESCE(SUM(est.NumeroSolicitudes) FILTER (WHERE est.EsPorDesembolsar), 0) AS PorDesembolsar
        , COALESCE(SUM(est.NumeroSolicitudes) FILTER (WHERE est.EsRechazada), 0) AS Rechazadas
        , COALESCE(SUM(est.NumeroSolicitudes) FILTER (WHERE est.EsDesistida), 0) AS Desistidas
        , SUM(est.DecididasEnEstandar) AS EnEstandar
    FROM Estado AS est
    WHERE est.IdFecha BETWEEN 20250101 AND 20260831
    GROUP BY ALL
)

-- El redondeo previo a 6 decimales evita que el último bit de una división decida el redondeo a 2.
, Tasa AS (
    SELECT
        'c13_' || LOWER(prd.NombreProducto) || '_' || coh.Periodo AS Prefijo
        , ROUND(
            100 * (coh.Desembolsadas + coh.SinDesembolso + coh.PorDesembolsar)
            / (coh.Desembolsadas + coh.SinDesembolso + coh.PorDesembolsar + coh.Rechazadas)
            , 6
        ) AS AprobacionPct
        , ROUND(100 * coh.Desistidas / coh.Ingresadas, 6) AS DesistimientoPct
        , ROUND(100 * coh.Desembolsadas / (coh.Desembolsadas + coh.SinDesembolso), 6) AS ConversionPct
        , ROUND(
            100 * coh.EnEstandar
            / (coh.Desembolsadas + coh.SinDesembolso + coh.PorDesembolsar + coh.Rechazadas)
            , 6
        ) AS EnEstandarPct
    FROM Cohorte AS coh
    INNER JOIN banca_dim_producto AS prd
        ON coh.IdProducto = prd.IdProducto
)

, Cifra AS (
    SELECT
        val.Codigo
        , val.Valor
    FROM Total AS tot
    CROSS JOIN
        LATERAL (
            VALUES
            ('c10_desembolsadas_filas', tot.Desembolsadas)
            , ('c10_desembolsadas_monto', tot.MontoDesembolsadas)
            , ('c11_aprobadas_por_desembolsar', tot.PorDesembolsar)
            , ('c11_aprobadas_sin_desembolso', tot.SinDesembolso)
            , ('c11_decididas', tot.Desembolsadas + tot.SinDesembolso + tot.PorDesembolsar + tot.Rechazadas)
            , ('c11_desembolsadas', tot.Desembolsadas)
            , ('c11_desistidas', tot.Desistidas)
            , ('c11_en_evaluacion', tot.EnEvaluacion)
            , ('c11_ingresadas', tot.Ingresadas)
            , ('c11_ingresadas_diciembre_2024', tot.IngresadasPrevias)
            , ('c11_rechazadas', tot.Rechazadas)
            , ('c12_decididas_en_estandar', tot.DecididasEnEstandar)
            , ('c12_dias_respuesta', tot.DiasRespuesta)
            , ('c12_monto_solicitado', tot.MontoSolicitado)
        ) AS val (Codigo, Valor)
    UNION ALL
    SELECT
        val.Codigo
        , val.Valor
    FROM Tasa AS tas
    CROSS JOIN
        LATERAL (
            VALUES
            (tas.Prefijo || '_aprobacion_pct', tas.AprobacionPct)
            , (tas.Prefijo || '_conversion_pct', tas.ConversionPct)
            , (tas.Prefijo || '_desistimiento_pct', tas.DesistimientoPct)
            , (tas.Prefijo || '_en_estandar_pct', tas.EnEstandarPct)
        ) AS val (Codigo, Valor)
)

SELECT
    Codigo
    , CAST(Valor AS DOUBLE) AS Valor
FROM Cifra
ORDER BY Codigo
