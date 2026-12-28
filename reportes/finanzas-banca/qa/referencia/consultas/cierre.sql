-- Propósito : calcula, para cada mes de cierre del año de corte, el cierre proyectado del año y cuánto depende de
--             otros ingresos y gastos de los meses por cerrar, con la regla de las medidas del modelo: con el
--             último mes, el forecast publicado; antes, el real al mes más el plan del resto.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, y las dimensiones de fechas y
--             rubros).
-- Salidas   : una fila por mes de cierre y concepto del cierre, con su valor en millones de soles; HayForecast
--             vale 1 en el último mes con real.
WITH Ultimo AS (
    SELECT MAX(IdFecha) AS IdUltimo
    FROM banca_hecho_resultado
)

, Corte AS (
    SELECT
        CAST(fch.NumeroMes AS INTEGER) AS Mes
        , fch.IdFecha AS IdCierre
        , fch.IdFecha // 10000 * 10000 + 101 AS IdInicio
        , fch.IdFecha // 10000 * 10000 + 1201 AS IdDiciembre
        , CASE WHEN fch.IdFecha = ult.IdUltimo THEN 1 ELSE 0 END AS HayForecast
    FROM banca_dim_fecha AS fch
    CROSS JOIN Ultimo AS ult
    WHERE
        fch.IdFecha // 10000 = ult.IdUltimo // 10000
        AND fch.IdFecha <= ult.IdUltimo
        AND fch.IdFecha % 100 = 1
)

, Movimiento AS (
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

-- El año anterior es el real completo del año previo: restar 10000 a un IdFecha retrocede un año.
, Cierre AS (
    SELECT
        cor.Mes
        , ANY_VALUE(cor.HayForecast) AS HayForecast
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 2 AND mov.IdFecha BETWEEN cor.IdInicio AND cor.IdDiciembre
        ) AS PlanAnual
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 1 AND mov.IdFecha BETWEEN cor.IdInicio - 10000 AND cor.IdDiciembre - 10000
        ) AS AnioAnterior
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 3 AND mov.IdFecha BETWEEN cor.IdInicio AND cor.IdDiciembre
        ) AS Forecast
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 1 AND mov.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
        ) AS RealAlMes
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdEscenario = 2 AND mov.IdFecha > cor.IdCierre AND mov.IdFecha <= cor.IdDiciembre
        ) AS PlanResto
        , SUM(mov.Monto) FILTER (
            WHERE
            mov.IdEscenario = 3
            AND mov.IdFecha > cor.IdCierre
            AND mov.IdFecha <= cor.IdDiciembre
            AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosRestoForecast
        , SUM(mov.Monto) FILTER (
            WHERE
            mov.IdEscenario = 2
            AND mov.IdFecha > cor.IdCierre
            AND mov.IdFecha <= cor.IdDiciembre
            AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosRestoPlan
        , SUM(mov.Monto) FILTER (
            WHERE
            mov.IdEscenario = 1
            AND mov.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            AND mov.CodigoRubro = 'otros_ingresos_gastos'
        ) AS OtrosAcumuladoReal
    FROM Corte AS cor
    CROSS JOIN Movimiento AS mov
    GROUP BY cor.Mes
)

, Proyectado AS (
    SELECT
        Mes
        , HayForecast
        , PlanAnual
        , AnioAnterior
        , OtrosRestoPlan
        , OtrosAcumuladoReal
        , RealAlMes + PlanResto AS RealMasPlanResto
        , CASE WHEN HayForecast = 1 THEN Forecast ELSE RealAlMes + PlanResto END AS CierreProyectado
        , CASE WHEN HayForecast = 1 THEN OtrosRestoForecast ELSE OtrosRestoPlan END AS OtrosRestoProyectado
    FROM Cierre
)

SELECT
    Mes
    , HayForecast
    , PlanAnual
    , AnioAnterior
    , CierreProyectado
    , OtrosRestoProyectado
    , OtrosRestoPlan
    , OtrosAcumuladoReal
    , RealMasPlanResto
    , CierreProyectado - OtrosRestoProyectado AS CierreSinOtrosResto
FROM Proyectado
ORDER BY Mes
