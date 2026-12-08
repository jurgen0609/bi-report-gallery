-- Propósito : calcula la utilidad neta de cada mes de 2026 por escenario y su acumulado del año.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, rubros y fechas).
-- Salidas   : una fila por mes de 2026, con real (enero a setiembre), plan, forecast, la línea de otros
--             ingresos y gastos de cada escenario y los acumulados. Montos en millones de soles.
WITH Movimiento AS (
    SELECT
        res.IdFecha
        , 1 AS IdEscenario
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    WHERE res.IdFecha BETWEEN 20260101 AND 20261201
    UNION ALL
    SELECT
        pln.IdFecha
        , pln.IdEscenario
        , rub.CodigoRubro
        , pln.Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        rub.Tipo = 'Resultado'
        AND pln.IdFecha BETWEEN 20260101 AND 20261201
)

, PorMes AS (
    SELECT
        fch.NumeroMes AS Mes
        , SUM(mov.Monto) FILTER (WHERE mov.IdEscenario = 1) AS Ejecutado
        , SUM(mov.Monto) FILTER (WHERE mov.IdEscenario = 2) AS Plan
        , SUM(mov.Monto) FILTER (WHERE mov.IdEscenario = 3) AS Forecast
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 1 AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosEjecutado
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 2 AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosPlan
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 3 AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosForecast
    FROM Movimiento AS mov
    INNER JOIN banca_dim_fecha AS fch
        ON mov.IdFecha = fch.IdFecha
    GROUP BY fch.NumeroMes
)

SELECT
    Mes
    , Ejecutado
    , Plan
    , Forecast
    , OtrosEjecutado
    , OtrosPlan
    , OtrosForecast
    , CASE
        WHEN Ejecutado IS NOT NULL THEN SUM(Ejecutado) OVER (ORDER BY Mes ROWS UNBOUNDED PRECEDING)
    END AS EjecutadoAcumulado
    , SUM(Plan) OVER (ORDER BY Mes ROWS UNBOUNDED PRECEDING) AS PlanAcumulado
    , SUM(Forecast) OVER (ORDER BY Mes ROWS UNBOUNDED PRECEDING) AS ForecastAcumulado
FROM PorMes
ORDER BY Mes
