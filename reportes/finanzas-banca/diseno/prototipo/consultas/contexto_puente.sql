-- Propósito : calcula, para cada mes de cierre del año de corte, el contexto que acompaña a las palancas de
--             volumen, riesgo, gastos y otros del puente.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado, plan y cartera, y las dimensiones de
--             fechas y rubros).
-- Salidas   : una fila por mes de cierre y concepto, con Ejecutado y Plan de enero al mes de cierre en millones de
--             soles; los saldos son el promedio simple de los fines de mes y el del mes de cierre.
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
        , 'Real' AS Escenario
        , rub.CodigoRubro
        , res.Monto
    FROM Corte AS cor
    INNER JOIN banca_hecho_resultado AS res
        ON res.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    UNION ALL
    SELECT
        cor.Mes
        , 'Plan' AS Escenario
        , rub.CodigoRubro
        , pln.Monto
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE pln.IdEscenario = 2
)

, Concepto AS (
    SELECT
        Mes
        , -SUM(Monto) FILTER (
            WHERE Escenario = 'Real' AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS GastoReal
        , -SUM(Monto) FILTER (
            WHERE Escenario = 'Plan' AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS GastoPlan
        , SUM(Monto) FILTER (
            WHERE
            Escenario = 'Real'
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS IngresoReal
        , SUM(Monto) FILTER (
            WHERE
            Escenario = 'Plan'
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS IngresoPlan
        , -SUM(Monto) FILTER (WHERE Escenario = 'Real' AND CodigoRubro = 'provisiones') AS RealProvisiones
        , -SUM(Monto) FILTER (WHERE Escenario = 'Plan' AND CodigoRubro = 'provisiones') AS PlanProvisiones
        , SUM(Monto) FILTER (WHERE Escenario = 'Real' AND CodigoRubro = 'ingresos_servicios') AS ServiciosReal
        , SUM(Monto) FILTER (WHERE Escenario = 'Plan' AND CodigoRubro = 'ingresos_servicios') AS ServiciosPlan
        , SUM(Monto) FILTER (WHERE Escenario = 'Real' AND CodigoRubro = 'otros_ingresos_gastos') AS OtrosReal
        , SUM(Monto) FILTER (WHERE Escenario = 'Plan' AND CodigoRubro = 'otros_ingresos_gastos') AS OtrosPlan
        , SUM(Monto) FILTER (WHERE Escenario = 'Real' AND CodigoRubro = 'impuesto_renta') AS ImpuestoReal
        , SUM(Monto) FILTER (WHERE Escenario = 'Plan' AND CodigoRubro = 'impuesto_renta') AS ImpuestoPlan
    FROM Movimiento
    GROUP BY Mes
)

, Saldo AS (
    SELECT
        cor.Mes
        , SUM(car.Saldo) / COUNT(DISTINCT car.IdFecha) AS Promedio
        , SUM(car.Saldo) FILTER (WHERE car.IdFecha = cor.IdCierre) AS Cierre
    FROM Corte AS cor
    INNER JOIN banca_hecho_cartera AS car
        ON car.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    GROUP BY cor.Mes
)

, SaldoPlan AS (
    SELECT
        cor.Mes
        , SUM(pln.Monto) / COUNT(DISTINCT pln.IdFecha) AS Promedio
        , SUM(pln.Monto) FILTER (WHERE pln.IdFecha = cor.IdCierre) AS Cierre
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND rub.CodigoRubro = 'meta_saldo_colocaciones'
    GROUP BY cor.Mes
)

SELECT
    Mes
    , 'gasto_operativo' AS Concepto
    , GastoReal AS Ejecutado
    , GastoPlan AS Plan
FROM Concepto
UNION ALL
SELECT
    Mes
    , 'ingreso_operativo' AS Concepto
    , IngresoReal AS Ejecutado
    , IngresoPlan AS Plan
FROM Concepto
UNION ALL
SELECT
    Mes
    , 'provisiones' AS Concepto
    , RealProvisiones AS Ejecutado
    , PlanProvisiones AS Plan
FROM Concepto
UNION ALL
SELECT
    Mes
    , 'servicios' AS Concepto
    , ServiciosReal AS Ejecutado
    , ServiciosPlan AS Plan
FROM Concepto
UNION ALL
SELECT
    Mes
    , 'otros_ingresos_gastos' AS Concepto
    , OtrosReal AS Ejecutado
    , OtrosPlan AS Plan
FROM Concepto
UNION ALL
SELECT
    Mes
    , 'impuesto' AS Concepto
    , ImpuestoReal AS Ejecutado
    , ImpuestoPlan AS Plan
FROM Concepto
UNION ALL
SELECT
    sld.Mes
    , 'saldo_promedio' AS Concepto
    , sld.Promedio AS Ejecutado
    , spl.Promedio AS Plan
FROM Saldo AS sld
INNER JOIN SaldoPlan AS spl
    ON sld.Mes = spl.Mes
UNION ALL
SELECT
    sld.Mes
    , 'saldo_cierre' AS Concepto
    , sld.Cierre AS Ejecutado
    , spl.Cierre AS Plan
FROM Saldo AS sld
INNER JOIN SaldoPlan AS spl
    ON sld.Mes = spl.Mes
ORDER BY Mes, Concepto
