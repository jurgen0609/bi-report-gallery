-- Propósito : calcula las tasas del embudo de las cohortes maduras, por producto y periodo (C13).
-- Entradas  : banca_hecho_solicitud y stg_banca_parametro_solicitud.
-- Salidas   : la vista banca_tasas_embudo; una fila por producto y periodo, en puntos porcentuales.
WITH Solicitud AS (
    SELECT
        IdProducto
        , IdFechaIngreso
        , Estado
        , DiasRespuesta
    FROM {{ ref('banca_hecho_solicitud') }}
)

-- La cohorte de 2026 llega hasta agosto: setiembre no ha madurado al corte.
, Cohorte AS (
    SELECT
        IdProducto
        , '2025' AS Periodo
        , Estado
        , DiasRespuesta
    FROM Solicitud
    WHERE IdFechaIngreso BETWEEN 20250101 AND 20251231
    UNION ALL
    SELECT
        IdProducto
        , '2026' AS Periodo
        , Estado
        , DiasRespuesta
    FROM Solicitud
    WHERE IdFechaIngreso BETWEEN 20260101 AND 20260831
)

, Conteo AS (
    SELECT
        coh.IdProducto
        , coh.Periodo
        , COUNT(*) AS Ingresadas
        , COUNT(*) FILTER (WHERE coh.Estado = 'Desembolsada') AS Desembolsadas
        , COUNT(*) FILTER (WHERE coh.Estado = 'Aprobada sin desembolso') AS SinDesembolso
        , COUNT(*) FILTER (WHERE coh.Estado = 'Aprobada por desembolsar al corte') AS PorDesembolsar
        , COUNT(*) FILTER (WHERE coh.Estado = 'Rechazada') AS Rechazadas
        , COUNT(*) FILTER (WHERE coh.Estado = 'Desistida en evaluación') AS Desistidas
        , COUNT(coh.DiasRespuesta) AS Decididas
        , COUNT(*) FILTER (WHERE coh.DiasRespuesta <= par.EstandarDias) AS EnEstandar
    FROM Cohorte AS coh
    INNER JOIN {{ ref('stg_banca_parametro_solicitud') }} AS par
        ON coh.IdProducto = par.IdProducto
    GROUP BY coh.IdProducto, coh.Periodo
)

SELECT
    IdProducto
    , Periodo
    , (Desembolsadas + SinDesembolso + PorDesembolsar) * 100.0
    / (Desembolsadas + SinDesembolso + PorDesembolsar + Rechazadas) AS AprobacionPct
    , Desistidas * 100.0 / Ingresadas AS DesistimientoPct
    , Desembolsadas * 100.0 / (Desembolsadas + SinDesembolso) AS ConversionPct
    , EnEstandar * 100.0 / Decididas AS EnEstandarPct
FROM Conteo
