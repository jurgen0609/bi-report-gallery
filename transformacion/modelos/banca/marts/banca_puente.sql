-- Propósito : descompone la utilidad real menos la planeada de enero a setiembre de 2026.
-- Entradas  : los hechos de resultado, plan y cartera, y la dimensión de rubros.
-- Salidas   : la vista banca_puente; una fila con las seis palancas y la brecha, sin redondear.
WITH Rubro AS (
    SELECT
        IdRubro
        , CodigoRubro
        , Tipo
    FROM {{ ref('banca_dim_rubro') }}
)

, Movimiento AS (
    SELECT
        'AC' AS Escenario
        , res.IdProducto
        , rub.CodigoRubro
        , rub.Tipo
        , res.Monto
    FROM {{ ref('banca_hecho_resultado') }} AS res
    INNER JOIN Rubro AS rub
        ON res.IdRubro = rub.IdRubro
    WHERE res.IdFecha BETWEEN 20260101 AND 20260901
    UNION ALL
    SELECT
        'PL' AS Escenario
        , pln.IdProducto
        , rub.CodigoRubro
        , rub.Tipo
        , pln.Monto
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN Rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdFecha BETWEEN 20260101 AND 20260901
        AND pln.IdEscenario = 2
)

-- El saldo del puente es el promedio simple de los saldos de fin de mes.
, SaldoReal AS (
    SELECT
        IdProducto
        , SUM(Saldo) / COUNT(DISTINCT IdFecha) AS Saldo
    FROM {{ ref('banca_hecho_cartera') }}
    WHERE IdFecha BETWEEN 20260101 AND 20260901
    GROUP BY IdProducto
)

, SaldoPlan AS (
    SELECT
        pln.IdProducto
        , SUM(pln.Monto) / COUNT(DISTINCT pln.IdFecha) AS Saldo
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN Rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdFecha BETWEEN 20260101 AND 20260901
        AND pln.IdEscenario = 2
        AND rub.CodigoRubro = 'meta_saldo_colocaciones'
    GROUP BY pln.IdProducto
)

, Margen AS (
    SELECT
        IdProducto
        , SUM(Monto) FILTER (WHERE Escenario = 'AC') AS MargenReal
        , SUM(Monto) FILTER (WHERE Escenario = 'PL') AS MargenPlan
    FROM Movimiento
    WHERE CodigoRubro IN ('ingresos_financieros', 'gastos_financieros')
    GROUP BY IdProducto
)

, PorProducto AS (
    SELECT
        mrg.IdProducto
        , sac.Saldo AS SaldoReal
        , spl.Saldo AS SaldoPlan
        , mrg.MargenPlan
        , mrg.MargenReal / sac.Saldo AS UnitarioReal
        , mrg.MargenPlan / spl.Saldo AS UnitarioPlan
    FROM Margen AS mrg
    INNER JOIN SaldoReal AS sac
        ON mrg.IdProducto = sac.IdProducto
    INNER JOIN SaldoPlan AS spl
        ON mrg.IdProducto = spl.IdProducto
)

, Total AS (
    SELECT
        SUM(SaldoReal) AS SaldoReal
        , SUM(SaldoPlan) AS SaldoPlan
        , SUM(MargenPlan) / SUM(SaldoPlan) AS UnitarioPlan
    FROM PorProducto
)

, PrecioVolumen AS (
    SELECT
        ANY_VALUE((tot.SaldoReal - tot.SaldoPlan) * tot.UnitarioPlan) AS Volumen
        , SUM((prd.SaldoReal - tot.SaldoReal * prd.SaldoPlan / tot.SaldoPlan) * prd.UnitarioPlan) AS Mix
        , SUM(prd.SaldoReal * (prd.UnitarioReal - prd.UnitarioPlan)) AS Tasa
    FROM PorProducto AS prd
    CROSS JOIN Total AS tot
)

, Brecha AS (
    SELECT
        CodigoRubro
        , COALESCE(SUM(Monto) FILTER (WHERE Escenario = 'AC'), 0)
        - COALESCE(SUM(Monto) FILTER (WHERE Escenario = 'PL'), 0) AS Brecha
    FROM Movimiento
    WHERE Tipo = 'Resultado'
    GROUP BY CodigoRubro
)

, Resto AS (
    SELECT
        SUM(Brecha) FILTER (WHERE CodigoRubro = 'provisiones') AS Riesgo
        , SUM(Brecha) FILTER (
            WHERE CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gastos
        , SUM(Brecha) FILTER (
            WHERE CodigoRubro IN ('ingresos_servicios', 'otros_ingresos_gastos', 'impuesto_renta')
        ) AS Otros
        , SUM(Brecha) AS BrechaUtilidad
    FROM Brecha
)

SELECT
    pvm.Volumen
    , pvm.Mix
    , pvm.Tasa
    , rst.Riesgo
    , rst.Gastos
    , rst.Otros
    , rst.BrechaUtilidad
FROM PrecioVolumen AS pvm
CROSS JOIN Resto AS rst
