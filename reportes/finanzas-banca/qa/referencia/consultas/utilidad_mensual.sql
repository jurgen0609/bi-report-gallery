-- Propósito : calcula la utilidad neta de cada mes del año de corte por escenario y su acumulado, del banco y la
--             contribución de cada producto.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, y las dimensiones de fechas,
--             productos y rubros).
-- Salidas   : una fila por producto y mes del año de corte; Producto vacío es el banco. Real hasta el último mes
--             con real, plan, forecast, la línea de otros ingresos y gastos de cada escenario y los acumulados.
--             Montos en millones de soles.
WITH Ultimo AS (
    SELECT MAX(IdFecha) AS IdUltimo
    FROM banca_hecho_resultado
)

, Movimiento AS (
    SELECT
        res.IdFecha
        , res.IdProducto
        , 1 AS IdEscenario
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    UNION ALL
    SELECT
        pln.IdFecha
        , pln.IdProducto
        , pln.IdEscenario
        , rub.CodigoRubro
        , pln.Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE rub.Tipo = 'Resultado'
)

, Nivel AS (
    SELECT
        CAST(NULL AS VARCHAR) AS Producto
        , IdProducto
    FROM banca_dim_producto
    UNION ALL
    SELECT
        NombreProducto AS Producto
        , IdProducto
    FROM banca_dim_producto
    WHERE NombreProducto <> 'Sin producto'
)

, PorMes AS (
    SELECT
        niv.Producto
        , CAST(fch.NumeroMes AS INTEGER) AS Mes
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
    INNER JOIN Nivel AS niv
        ON mov.IdProducto = niv.IdProducto
    INNER JOIN banca_dim_fecha AS fch
        ON mov.IdFecha = fch.IdFecha
    CROSS JOIN Ultimo AS ult
    WHERE mov.IdFecha // 10000 = ult.IdUltimo // 10000
    GROUP BY
        niv.Producto
        , fch.NumeroMes
)

SELECT
    Producto
    , Mes
    , Ejecutado
    , Plan
    , Forecast
    , OtrosEjecutado
    , OtrosPlan
    , OtrosForecast
    , CASE
        WHEN Ejecutado IS NOT NULL
            THEN SUM(Ejecutado) OVER (PARTITION BY Producto ORDER BY Mes ROWS UNBOUNDED PRECEDING)
    END AS EjecutadoAcumulado
    , SUM(Plan) OVER (PARTITION BY Producto ORDER BY Mes ROWS UNBOUNDED PRECEDING) AS PlanAcumulado
    , SUM(Forecast) OVER (PARTITION BY Producto ORDER BY Mes ROWS UNBOUNDED PRECEDING) AS ForecastAcumulado
FROM PorMes
ORDER BY
    Producto NULLS FIRST
    , Mes
