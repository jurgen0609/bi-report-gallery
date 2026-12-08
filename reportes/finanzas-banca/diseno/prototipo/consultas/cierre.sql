-- Propósito : calcula el cierre proyectado de 2026 y cuánto depende de otros ingresos y gastos del T4.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, y rubros).
-- Salidas   : una fila por concepto del cierre, con su valor en millones de soles.
WITH Movimiento AS (
    SELECT
        res.IdFecha
        , 1 AS IdEscenario
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    UNION ALL
    SELECT
        pln.IdFecha
        , pln.IdEscenario
        , rub.CodigoRubro
        , pln.Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE rub.Tipo = 'Resultado'
)

, Cierre AS (
    SELECT
        SUM(Monto) FILTER (WHERE IdEscenario = 3 AND IdFecha BETWEEN 20260101 AND 20261201) AS Forecast
        , SUM(Monto) FILTER (WHERE IdEscenario = 2 AND IdFecha BETWEEN 20260101 AND 20261201) AS Plan
        , SUM(Monto) FILTER (WHERE IdEscenario = 1 AND IdFecha BETWEEN 20250101 AND 20251201) AS AnioAnterior
        , SUM(Monto) FILTER (
            WHERE
            IdEscenario = 3
            AND IdFecha BETWEEN 20261001 AND 20261201
            AND CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosT4Forecast
        , SUM(Monto) FILTER (
            WHERE
            IdEscenario = 2
            AND IdFecha BETWEEN 20261001 AND 20261201
            AND CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosT4Plan
        , SUM(Monto) FILTER (
            WHERE
            IdEscenario = 1
            AND IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosEneSetReal
    FROM Movimiento
)

SELECT
    'cierre_forecast' AS Concepto
    , Forecast AS Valor
FROM Cierre
UNION ALL
SELECT
    'plan_anual' AS Concepto
    , Plan AS Valor
FROM Cierre
UNION ALL
SELECT
    'anio_anterior' AS Concepto
    , AnioAnterior AS Valor
FROM Cierre
UNION ALL
SELECT
    'otros_t4_forecast' AS Concepto
    , OtrosT4Forecast AS Valor
FROM Cierre
UNION ALL
SELECT
    'otros_t4_plan' AS Concepto
    , OtrosT4Plan AS Valor
FROM Cierre
UNION ALL
SELECT
    'otros_ene_set_real' AS Concepto
    , OtrosEneSetReal AS Valor
FROM Cierre
UNION ALL
SELECT
    'cierre_sin_otros_t4' AS Concepto
    , Forecast - OtrosT4Forecast AS Valor
FROM Cierre
