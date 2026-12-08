-- Propósito : calcula las cifras de las tarjetas y de los bloques de cartera al cierre de setiembre de 2026.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado, plan, cartera, desembolso y
--             patrimonio, y la dimensión de rubros).
-- Salidas   : una fila por indicador, con Ejecutado, Plan y AnioAnterior; Plan va vacío donde no hay meta.
--             Montos en millones de soles y razones en porcentaje.
WITH Ejecutado AS (
    SELECT
        res.IdFecha
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
)

, Plan AS (
    SELECT
        pln.IdFecha
        , rub.CodigoRubro
        , rub.Tipo
        , pln.Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE pln.IdEscenario = 2
)

-- La eficiencia divide el gasto operativo entre el margen bruto más los servicios: los gastos llevan signo
-- negativo en el estado de resultados.
, Resultado AS (
    SELECT
        SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20260101 AND 20260901) AS Utilidad
        , SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20250101 AND 20250901) AS UtilidadPrevia
        , -SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
        , -SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20250101 AND 20250901
            AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS GastoPrevio
        , SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20250101 AND 20250901
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS IngresoPrevio
    FROM Ejecutado
)

, ResultadoPlan AS (
    SELECT
        SUM(Monto) FILTER (WHERE Tipo = 'Resultado' AND IdFecha BETWEEN 20260101 AND 20260901) AS Utilidad
        , -SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
        , SUM(Monto) FILTER (WHERE IdFecha = 20260901 AND CodigoRubro = 'meta_saldo_colocaciones') AS Colocaciones
        , SUM(Monto) FILTER (WHERE IdFecha = 20260901 AND CodigoRubro = 'meta_saldo_atrasada') AS Atrasada
        , SUM(Monto) FILTER (
            WHERE IdFecha BETWEEN 20260101 AND 20260901 AND CodigoRubro = 'meta_desembolsos'
        ) AS Desembolsos
    FROM Plan
)

, Cartera AS (
    SELECT
        SUM(Saldo) FILTER (WHERE IdFecha = 20260901) AS Colocaciones
        , SUM(Saldo) FILTER (WHERE IdFecha = 20250901) AS ColocacionesPrevias
        , SUM(Saldo) FILTER (WHERE IdFecha = 20260901 AND Estado IN ('Vencido', 'Judicial')) AS Atrasada
        , SUM(Saldo) FILTER (WHERE IdFecha = 20250901 AND Estado IN ('Vencido', 'Judicial')) AS AtrasadaPrevia
        , SUM(SaldoProvisiones) FILTER (WHERE IdFecha = 20260901) AS Provisiones
        , SUM(SaldoProvisiones) FILTER (WHERE IdFecha = 20250901) AS SaldoPrevioProvisiones
    FROM banca_hecho_cartera
)

, Desembolso AS (
    SELECT
        SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20260101 AND 20260930) AS Monto
        , SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20250101 AND 20250930) AS MontoPrevio
        , COUNT(*) FILTER (WHERE IdFecha BETWEEN 20260101 AND 20260930) AS Filas
        , COUNT(*) FILTER (WHERE IdFecha BETWEEN 20250101 AND 20250930) AS FilasPrevias
    FROM banca_hecho_desembolso
)

-- El ROE acumulado anualiza la utilidad de nueve meses sobre el promedio simple de los patrimonios de cierre
-- desde diciembre del año anterior (spec, K2).
, Patrimonio AS (
    SELECT
        AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha BETWEEN 20251201 AND 20260901
        ) AS PromedioReal
        , AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 2 AND pat.IdFecha BETWEEN 20251201 AND 20260901
        ) AS PromedioPlan
        , AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha BETWEEN 20241201 AND 20250901
        ) AS PromedioPrevio
        , SUM(pat.PatrimonioCierre) FILTER (WHERE pat.IdEscenario = 1 AND pat.IdFecha = 20260901) AS Cierre
        , SUM(pat.PatrimonioCierre) FILTER (WHERE pat.IdEscenario = 2 AND pat.IdFecha = 20260901) AS CierrePlan
        , SUM(pat.PatrimonioCierre) FILTER (WHERE pat.IdEscenario = 1 AND pat.IdFecha = 20250901) AS CierrePrevio
    FROM banca_hecho_patrimonio AS pat
)

SELECT
    'utilidad' AS Indicador
    , res.Utilidad AS Ejecutado
    , rpl.Utilidad AS Plan
    , res.UtilidadPrevia AS AnioAnterior
FROM Resultado AS res
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'roe' AS Indicador
    , 100 * res.Utilidad * 12 / 9 / pat.PromedioReal AS Ejecutado
    , 100 * rpl.Utilidad * 12 / 9 / pat.PromedioPlan AS Plan
    , 100 * res.UtilidadPrevia * 12 / 9 / pat.PromedioPrevio AS AnioAnterior
FROM Resultado AS res
CROSS JOIN ResultadoPlan AS rpl
CROSS JOIN Patrimonio AS pat
UNION ALL
SELECT
    'colocaciones' AS Indicador
    , car.Colocaciones AS Ejecutado
    , rpl.Colocaciones AS Plan
    , car.ColocacionesPrevias AS AnioAnterior
FROM Cartera AS car
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'morosidad' AS Indicador
    , 100 * car.Atrasada / car.Colocaciones AS Ejecutado
    , 100 * rpl.Atrasada / rpl.Colocaciones AS Plan
    , 100 * car.AtrasadaPrevia / car.ColocacionesPrevias AS AnioAnterior
FROM Cartera AS car
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'eficiencia' AS Indicador
    , 100 * res.Gasto / res.Ingreso AS Ejecutado
    , 100 * rpl.Gasto / rpl.Ingreso AS Plan
    , 100 * res.GastoPrevio / res.IngresoPrevio AS AnioAnterior
FROM Resultado AS res
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'cartera_atrasada' AS Indicador
    , car.Atrasada AS Ejecutado
    , rpl.Atrasada AS Plan
    , car.AtrasadaPrevia AS AnioAnterior
FROM Cartera AS car
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'cobertura' AS Indicador
    , 100 * car.Provisiones / car.Atrasada AS Ejecutado
    , NULL AS Plan
    , 100 * car.SaldoPrevioProvisiones / car.AtrasadaPrevia AS AnioAnterior
FROM Cartera AS car
UNION ALL
SELECT
    'patrimonio' AS Indicador
    , pat.Cierre AS Ejecutado
    , pat.CierrePlan AS Plan
    , pat.CierrePrevio AS AnioAnterior
FROM Patrimonio AS pat
UNION ALL
SELECT
    'desembolsos_monto' AS Indicador
    , dsm.Monto AS Ejecutado
    , rpl.Desembolsos AS Plan
    , dsm.MontoPrevio AS AnioAnterior
FROM Desembolso AS dsm
CROSS JOIN ResultadoPlan AS rpl
UNION ALL
SELECT
    'desembolsos_filas' AS Indicador
    , dsm.Filas AS Ejecutado
    , NULL AS Plan
    , dsm.FilasPrevias AS AnioAnterior
FROM Desembolso AS dsm
