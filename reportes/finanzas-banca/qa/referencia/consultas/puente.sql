-- Propósito : descompone, para cada mes de cierre del año de corte, la utilidad real menos la planeada en sus seis
--             palancas, con las fórmulas de K8 de la spec (las de la vista banca_puente, con el mes como corte).
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado, plan y cartera, y las dimensiones de
--             fechas y rubros).
-- Salidas   : una fila por mes de cierre y paso del puente, del plan al real, con su orden y su valor en millones
--             de soles.
WITH Ultimo AS (
    SELECT MAX(IdFecha) AS IdUltimo
    FROM banca_hecho_resultado
)

-- Los hechos mensuales usan como IdFecha el primer día del mes: un mes de cierre es su fila del día 1.
, Corte AS (
    SELECT
        CAST(fch.NumeroMes AS INTEGER) AS Mes
        , fch.IdFecha AS IdCierre
        , fch.IdFecha // 10000 * 10000 + 101 AS IdInicio
    FROM banca_dim_fecha AS fch
    CROSS JOIN Ultimo AS ult
    WHERE
        fch.IdFecha // 10000 = ult.IdUltimo // 10000
        AND fch.IdFecha <= ult.IdUltimo
        AND fch.IdFecha % 100 = 1
)

, Movimiento AS (
    SELECT
        cor.Mes
        , 'AC' AS Escenario
        , res.IdProducto
        , rub.CodigoRubro
        , rub.Tipo
        , res.Monto
    FROM Corte AS cor
    INNER JOIN banca_hecho_resultado AS res
        ON res.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    UNION ALL
    SELECT
        cor.Mes
        , 'PL' AS Escenario
        , pln.IdProducto
        , rub.CodigoRubro
        , rub.Tipo
        , pln.Monto
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE pln.IdEscenario = 2
)

-- El saldo del puente es el promedio simple de los saldos de fin de mes de enero al cierre.
, SaldoReal AS (
    SELECT
        cor.Mes
        , car.IdProducto
        , SUM(car.Saldo) / COUNT(DISTINCT car.IdFecha) AS Saldo
    FROM Corte AS cor
    INNER JOIN banca_hecho_cartera AS car
        ON car.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    GROUP BY
        cor.Mes
        , car.IdProducto
)

, SaldoPlan AS (
    SELECT
        cor.Mes
        , pln.IdProducto
        , SUM(pln.Monto) / COUNT(DISTINCT pln.IdFecha) AS Saldo
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND rub.CodigoRubro = 'meta_saldo_colocaciones'
    GROUP BY
        cor.Mes
        , pln.IdProducto
)

, Margen AS (
    SELECT
        Mes
        , IdProducto
        , SUM(Monto) FILTER (WHERE Escenario = 'AC') AS MargenReal
        , SUM(Monto) FILTER (WHERE Escenario = 'PL') AS MargenPlan
    FROM Movimiento
    WHERE CodigoRubro IN ('ingresos_financieros', 'gastos_financieros')
    GROUP BY
        Mes
        , IdProducto
)

, PorProducto AS (
    SELECT
        mrg.Mes
        , mrg.IdProducto
        , sac.Saldo AS SaldoReal
        , spl.Saldo AS SaldoPlan
        , mrg.MargenPlan
        , mrg.MargenReal / sac.Saldo AS UnitarioReal
        , mrg.MargenPlan / spl.Saldo AS UnitarioPlan
    FROM Margen AS mrg
    INNER JOIN SaldoReal AS sac
        ON
            mrg.Mes = sac.Mes
            AND mrg.IdProducto = sac.IdProducto
    INNER JOIN SaldoPlan AS spl
        ON
            mrg.Mes = spl.Mes
            AND mrg.IdProducto = spl.IdProducto
)

, Total AS (
    SELECT
        Mes
        , SUM(SaldoReal) AS SaldoReal
        , SUM(SaldoPlan) AS SaldoPlan
        , SUM(MargenPlan) / SUM(SaldoPlan) AS UnitarioPlan
    FROM PorProducto
    GROUP BY Mes
)

, PrecioVolumen AS (
    SELECT
        prd.Mes
        , ANY_VALUE((tot.SaldoReal - tot.SaldoPlan) * tot.UnitarioPlan) AS Volumen
        , SUM((prd.SaldoReal - tot.SaldoReal * prd.SaldoPlan / tot.SaldoPlan) * prd.UnitarioPlan) AS Mix
        , SUM(prd.SaldoReal * (prd.UnitarioReal - prd.UnitarioPlan)) AS Tasa
    FROM PorProducto AS prd
    INNER JOIN Total AS tot
        ON prd.Mes = tot.Mes
    GROUP BY prd.Mes
)

, Brecha AS (
    SELECT
        Mes
        , CodigoRubro
        , COALESCE(SUM(Monto) FILTER (WHERE Escenario = 'AC'), 0)
        - COALESCE(SUM(Monto) FILTER (WHERE Escenario = 'PL'), 0) AS Brecha
        , COALESCE(SUM(Monto) FILTER (WHERE Escenario = 'PL'), 0) AS Plan
    FROM Movimiento
    WHERE Tipo = 'Resultado'
    GROUP BY
        Mes
        , CodigoRubro
)

, Resto AS (
    SELECT
        Mes
        , SUM(Plan) AS Plan
        , SUM(Brecha) FILTER (WHERE CodigoRubro = 'provisiones') AS Riesgo
        , SUM(Brecha) FILTER (
            WHERE CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gastos
        , SUM(Brecha) FILTER (
            WHERE CodigoRubro IN ('ingresos_servicios', 'otros_ingresos_gastos', 'impuesto_renta')
        ) AS Otros
        , SUM(Brecha) AS BrechaUtilidad
    FROM Brecha
    GROUP BY Mes
)

, Palanca AS (
    SELECT
        rst.Mes
        , rst.Plan
        , pvm.Volumen
        , pvm.Mix
        , pvm.Tasa
        , rst.Riesgo
        , rst.Gastos
        , rst.Otros
        , rst.Plan + rst.BrechaUtilidad AS UtilidadReal
    FROM Resto AS rst
    INNER JOIN PrecioVolumen AS pvm
        ON rst.Mes = pvm.Mes
)

SELECT
    pal.Mes
    , pas.Orden
    , pas.Paso
    , CASE pas.Paso
        WHEN 'plan' THEN pal.Plan
        WHEN 'volumen' THEN pal.Volumen
        WHEN 'mix' THEN pal.Mix
        WHEN 'tasa' THEN pal.Tasa
        WHEN 'riesgo' THEN pal.Riesgo
        WHEN 'gastos' THEN pal.Gastos
        WHEN 'otros' THEN pal.Otros
        WHEN 'real' THEN pal.UtilidadReal
    END AS Valor
FROM Palanca AS pal
CROSS JOIN (
    VALUES
    (1, 'plan')
    , (2, 'volumen')
    , (3, 'mix')
    , (4, 'tasa')
    , (5, 'riesgo')
    , (6, 'gastos')
    , (7, 'otros')
    , (8, 'real')
) AS pas (Orden, Paso)
ORDER BY
    pal.Mes
    , pas.Orden
