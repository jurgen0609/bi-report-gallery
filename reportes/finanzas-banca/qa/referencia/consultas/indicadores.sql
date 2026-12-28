-- Propósito : calcula las cifras de los indicadores y de la cartera para cada mes de cierre del año de corte.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado, plan, cartera, desembolso y
--             patrimonio, y las dimensiones de fechas y rubros).
-- Salidas   : una fila por mes de cierre e indicador, con Ejecutado, Plan y AnioAnterior; Plan va vacío donde no
--             hay meta. Los flujos van de enero al mes de cierre y los saldos son los del mes de cierre. Montos en
--             millones de soles y razones en porcentaje.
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
        , fch.IdFecha - 10000 AS IdCierrePrevio
        , fch.IdFecha // 10000 * 10000 + 101 - 10000 AS IdInicioPrevio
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
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
)

, MovimientoPlan AS (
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
        cor.Mes
        , SUM(mov.Monto) FILTER (WHERE mov.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre) AS Utilidad
        , SUM(mov.Monto) FILTER (
            WHERE mov.IdFecha BETWEEN cor.IdInicioPrevio AND cor.IdCierrePrevio
        ) AS UtilidadPrevia
        , -SUM(mov.Monto) FILTER (
            WHERE
            mov.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            AND mov.CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(mov.Monto) FILTER (
            WHERE
            mov.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            AND mov.CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
        , -SUM(mov.Monto) FILTER (
            WHERE
            mov.IdFecha BETWEEN cor.IdInicioPrevio AND cor.IdCierrePrevio
            AND mov.CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS GastoPrevio
        , SUM(mov.Monto) FILTER (
            WHERE
            mov.IdFecha BETWEEN cor.IdInicioPrevio AND cor.IdCierrePrevio
            AND mov.CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS IngresoPrevio
    FROM Corte AS cor
    CROSS JOIN Movimiento AS mov
    GROUP BY cor.Mes
)

, ResultadoPlan AS (
    SELECT
        cor.Mes
        , SUM(mpl.Monto) FILTER (
            WHERE mpl.Tipo = 'Resultado' AND mpl.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
        ) AS Utilidad
        , -SUM(mpl.Monto) FILTER (
            WHERE
            mpl.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            AND mpl.CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(mpl.Monto) FILTER (
            WHERE
            mpl.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            AND mpl.CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
        , SUM(mpl.Monto) FILTER (
            WHERE mpl.IdFecha = cor.IdCierre AND mpl.CodigoRubro = 'meta_saldo_colocaciones'
        ) AS Colocaciones
        , SUM(mpl.Monto) FILTER (
            WHERE mpl.IdFecha = cor.IdCierre AND mpl.CodigoRubro = 'meta_saldo_atrasada'
        ) AS Atrasada
        , SUM(mpl.Monto) FILTER (
            WHERE mpl.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre AND mpl.CodigoRubro = 'meta_desembolsos'
        ) AS Desembolsos
    FROM Corte AS cor
    CROSS JOIN MovimientoPlan AS mpl
    GROUP BY cor.Mes
)

, Cartera AS (
    SELECT
        cor.Mes
        , SUM(car.Saldo) FILTER (WHERE car.IdFecha = cor.IdCierre) AS Colocaciones
        , SUM(car.Saldo) FILTER (WHERE car.IdFecha = cor.IdCierrePrevio) AS ColocacionesPrevias
        , SUM(car.Saldo) FILTER (
            WHERE car.IdFecha = cor.IdCierre AND car.Estado IN ('Vencido', 'Judicial')
        ) AS Atrasada
        , SUM(car.Saldo) FILTER (
            WHERE car.IdFecha = cor.IdCierrePrevio AND car.Estado IN ('Vencido', 'Judicial')
        ) AS AtrasadaPrevia
        , SUM(car.SaldoProvisiones) FILTER (WHERE car.IdFecha = cor.IdCierre) AS Provisiones
        , SUM(car.SaldoProvisiones) FILTER (WHERE car.IdFecha = cor.IdCierrePrevio) AS SaldoPrevioProvisiones
    FROM Corte AS cor
    INNER JOIN banca_hecho_cartera AS car
        ON car.IdFecha IN (cor.IdCierre, cor.IdCierrePrevio)
    GROUP BY cor.Mes
)

-- El desembolso es diario: el mes de cierre llega hasta el día anterior al primero del mes siguiente.
, Desembolso AS (
    SELECT
        cor.Mes
        , SUM(dsm.Monto) FILTER (WHERE dsm.IdFecha >= cor.IdInicio) AS Monto
        , SUM(dsm.Monto) FILTER (WHERE dsm.IdFecha < cor.IdInicio) AS MontoPrevio
        , COUNT(*) FILTER (WHERE dsm.IdFecha >= cor.IdInicio) AS Filas
        , COUNT(*) FILTER (WHERE dsm.IdFecha < cor.IdInicio) AS FilasPrevias
    FROM Corte AS cor
    INNER JOIN banca_hecho_desembolso AS dsm
        ON (
            cor.IdInicio <= dsm.IdFecha
            AND cor.IdCierre + 100 > dsm.IdFecha
        )
        OR (
            cor.IdInicioPrevio <= dsm.IdFecha
            AND cor.IdCierrePrevio + 100 > dsm.IdFecha
        )
    GROUP BY cor.Mes
)

-- El ROE anualiza la utilidad acumulada sobre el promedio simple de los patrimonios de cierre desde diciembre
-- del año anterior (spec, K2): restar 8900 a un 1 de enero da el 1 de diciembre previo.
, Patrimonio AS (
    SELECT
        cor.Mes
        , AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha BETWEEN cor.IdInicio - 8900 AND cor.IdCierre
        ) AS PromedioReal
        , AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 2 AND pat.IdFecha BETWEEN cor.IdInicio - 8900 AND cor.IdCierre
        ) AS PromedioPlan
        , AVG(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha BETWEEN cor.IdInicioPrevio - 8900 AND cor.IdCierrePrevio
        ) AS PromedioPrevio
        , SUM(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha = cor.IdCierre
        ) AS Cierre
        , SUM(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 2 AND pat.IdFecha = cor.IdCierre
        ) AS CierrePlan
        , SUM(pat.PatrimonioCierre) FILTER (
            WHERE pat.IdEscenario = 1 AND pat.IdFecha = cor.IdCierrePrevio
        ) AS CierrePrevio
    FROM Corte AS cor
    CROSS JOIN banca_hecho_patrimonio AS pat
    GROUP BY cor.Mes
)

, Base AS (
    SELECT
        res.Mes
        , res.Utilidad
        , res.UtilidadPrevia
        , res.Gasto
        , res.Ingreso
        , res.GastoPrevio
        , res.IngresoPrevio
        , rpl.Utilidad AS UtilidadPlan
        , rpl.Gasto AS GastoPlan
        , rpl.Ingreso AS IngresoPlan
        , rpl.Colocaciones AS ColocacionesPlan
        , rpl.Atrasada AS AtrasadaPlan
        , rpl.Desembolsos AS DesembolsosPlan
        , car.Colocaciones
        , car.ColocacionesPrevias
        , car.Atrasada
        , car.AtrasadaPrevia
        , car.Provisiones
        , car.SaldoPrevioProvisiones
        , dsm.Monto AS DesembolsosMonto
        , dsm.MontoPrevio AS DesembolsosMontoPrevio
        , dsm.Filas AS DesembolsosFilas
        , dsm.FilasPrevias AS DesembolsosFilasPrevias
        , pat.PromedioReal
        , pat.PromedioPlan
        , pat.PromedioPrevio
        , pat.Cierre AS Patrimonio
        , pat.CierrePlan AS PatrimonioPlan
        , pat.CierrePrevio AS PatrimonioPrevio
    FROM Resultado AS res
    INNER JOIN ResultadoPlan AS rpl
        ON res.Mes = rpl.Mes
    INNER JOIN Cartera AS car
        ON res.Mes = car.Mes
    INNER JOIN Desembolso AS dsm
        ON res.Mes = dsm.Mes
    INNER JOIN Patrimonio AS pat
        ON res.Mes = pat.Mes
)

SELECT
    Mes
    , 'utilidad' AS Indicador
    , Utilidad AS Ejecutado
    , UtilidadPlan AS Plan
    , UtilidadPrevia AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'roe' AS Indicador
    , 100 * Utilidad * 12 / Mes / PromedioReal AS Ejecutado
    , 100 * UtilidadPlan * 12 / Mes / PromedioPlan AS Plan
    , 100 * UtilidadPrevia * 12 / Mes / PromedioPrevio AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'colocaciones' AS Indicador
    , Colocaciones AS Ejecutado
    , ColocacionesPlan AS Plan
    , ColocacionesPrevias AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'morosidad' AS Indicador
    , 100 * Atrasada / Colocaciones AS Ejecutado
    , 100 * AtrasadaPlan / ColocacionesPlan AS Plan
    , 100 * AtrasadaPrevia / ColocacionesPrevias AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'eficiencia' AS Indicador
    , 100 * Gasto / Ingreso AS Ejecutado
    , 100 * GastoPlan / IngresoPlan AS Plan
    , 100 * GastoPrevio / IngresoPrevio AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'cartera_atrasada' AS Indicador
    , Atrasada AS Ejecutado
    , AtrasadaPlan AS Plan
    , AtrasadaPrevia AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'cobertura' AS Indicador
    , 100 * Provisiones / Atrasada AS Ejecutado
    , NULL AS Plan
    , 100 * SaldoPrevioProvisiones / AtrasadaPrevia AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'patrimonio' AS Indicador
    , Patrimonio AS Ejecutado
    , PatrimonioPlan AS Plan
    , PatrimonioPrevio AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'desembolsos_monto' AS Indicador
    , DesembolsosMonto AS Ejecutado
    , DesembolsosPlan AS Plan
    , DesembolsosMontoPrevio AS AnioAnterior
FROM Base
UNION ALL
SELECT
    Mes
    , 'desembolsos_filas' AS Indicador
    , DesembolsosFilas AS Ejecutado
    , NULL AS Plan
    , DesembolsosFilasPrevias AS AnioAnterior
FROM Base
ORDER BY Mes, Indicador
