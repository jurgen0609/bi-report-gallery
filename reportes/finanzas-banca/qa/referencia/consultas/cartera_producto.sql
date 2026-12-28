-- Propósito : calcula la cartera y los desembolsos de cada producto, y del banco, para cada mes de cierre del año
--             de corte, contra su plan y el año anterior.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de cartera, desembolso y plan, y las dimensiones de
--             fechas, productos y rubros).
-- Salidas   : una fila por mes de cierre y producto con cartera; Producto vacío es el banco. Saldos del mes de
--             cierre y desembolsos de enero al mes de cierre en millones de soles; morosidad (cartera atrasada sobre
--             colocaciones) y cobertura (provisiones sobre cartera atrasada) en porcentaje.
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

-- Restar 10000 a un IdFecha retrocede un año.
, Saldo AS (
    SELECT
        cor.Mes
        , car.IdProducto
        , SUM(car.Saldo) FILTER (WHERE car.IdFecha = cor.IdCierre) AS Colocaciones
        , SUM(car.Saldo) FILTER (
            WHERE car.IdFecha = cor.IdCierre AND car.Estado IN ('Vencido', 'Judicial')
        ) AS Atrasada
        , SUM(car.SaldoProvisiones) FILTER (WHERE car.IdFecha = cor.IdCierre) AS Provisiones
        , SUM(car.Saldo) FILTER (WHERE car.IdFecha = cor.IdCierre - 10000) AS ColocacionesPrevias
        , SUM(car.Saldo) FILTER (
            WHERE car.IdFecha = cor.IdCierre - 10000 AND car.Estado IN ('Vencido', 'Judicial')
        ) AS AtrasadaPrevia
        , SUM(car.SaldoProvisiones) FILTER (WHERE car.IdFecha = cor.IdCierre - 10000) AS SaldoPrevioProvisiones
    FROM Corte AS cor
    INNER JOIN banca_hecho_cartera AS car
        ON car.IdFecha IN (cor.IdCierre, cor.IdCierre - 10000)
    GROUP BY
        cor.Mes
        , car.IdProducto
)

, Meta AS (
    SELECT
        cor.Mes
        , pln.IdProducto
        , SUM(pln.Monto) FILTER (
            WHERE pln.IdFecha = cor.IdCierre AND rub.CodigoRubro = 'meta_saldo_colocaciones'
        ) AS Colocaciones
        , SUM(pln.Monto) FILTER (
            WHERE pln.IdFecha = cor.IdCierre AND rub.CodigoRubro = 'meta_saldo_atrasada'
        ) AS Atrasada
        , SUM(pln.Monto) FILTER (WHERE rub.CodigoRubro = 'meta_desembolsos') AS Desembolsos
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE pln.IdEscenario = 2
    GROUP BY
        cor.Mes
        , pln.IdProducto
)

-- El desembolso es diario: el mes de cierre llega hasta el día anterior al primero del mes siguiente.
, Desembolso AS (
    SELECT
        cor.Mes
        , dsm.IdProducto
        , SUM(dsm.Monto) FILTER (WHERE dsm.IdFecha >= cor.IdInicio) AS Monto
        , SUM(dsm.Monto) FILTER (WHERE dsm.IdFecha < cor.IdInicio) AS MontoPrevio
    FROM Corte AS cor
    INNER JOIN banca_hecho_desembolso AS dsm
        ON (
            cor.IdInicio <= dsm.IdFecha
            AND cor.IdCierre + 100 > dsm.IdFecha
        )
        OR (
            cor.IdInicio - 10000 <= dsm.IdFecha
            AND cor.IdCierre - 10000 + 100 > dsm.IdFecha
        )
    GROUP BY
        cor.Mes
        , dsm.IdProducto
)

, PorProducto AS (
    SELECT
        sld.Mes
        , prd.NombreProducto AS Producto
        , sld.Colocaciones
        , sld.Atrasada
        , sld.Provisiones
        , sld.ColocacionesPrevias
        , sld.AtrasadaPrevia
        , sld.SaldoPrevioProvisiones
        , mta.Colocaciones AS ColocacionesMeta
        , mta.Atrasada AS AtrasadaMeta
        , mta.Desembolsos AS DesembolsosMeta
        , dsm.Monto AS Desembolsos
        , dsm.MontoPrevio AS DesembolsosPrevios
    FROM Saldo AS sld
    INNER JOIN banca_dim_producto AS prd
        ON sld.IdProducto = prd.IdProducto
    INNER JOIN Meta AS mta
        ON
            sld.Mes = mta.Mes
            AND sld.IdProducto = mta.IdProducto
    INNER JOIN Desembolso AS dsm
        ON
            sld.Mes = dsm.Mes
            AND sld.IdProducto = dsm.IdProducto
)

, Nivel AS (
    SELECT *
    FROM PorProducto
    UNION ALL
    SELECT
        Mes
        , NULL AS Producto
        , SUM(Colocaciones) AS Colocaciones
        , SUM(Atrasada) AS Atrasada
        , SUM(Provisiones) AS Provisiones
        , SUM(ColocacionesPrevias) AS ColocacionesPrevias
        , SUM(AtrasadaPrevia) AS AtrasadaPrevia
        , SUM(SaldoPrevioProvisiones) AS SaldoPrevioProvisiones
        , SUM(ColocacionesMeta) AS ColocacionesMeta
        , SUM(AtrasadaMeta) AS AtrasadaMeta
        , SUM(DesembolsosMeta) AS DesembolsosMeta
        , SUM(Desembolsos) AS Desembolsos
        , SUM(DesembolsosPrevios) AS DesembolsosPrevios
    FROM PorProducto
    GROUP BY Mes
)

SELECT
    Mes
    , Producto
    , Colocaciones
    , ColocacionesMeta AS ColocacionesPlan
    , Desembolsos
    , DesembolsosMeta
    , DesembolsosPrevios AS DesembolsosAnioAnterior
    , 100 * Atrasada / Colocaciones AS Morosidad
    , 100 * AtrasadaMeta / ColocacionesMeta AS MorosidadPlan
    , 100 * AtrasadaPrevia / ColocacionesPrevias AS MorosidadAnioAnterior
    , 100 * Provisiones / Atrasada AS Cobertura
    , 100 * SaldoPrevioProvisiones / AtrasadaPrevia AS CoberturaAnioAnterior
FROM Nivel
ORDER BY
    Mes
    , Producto NULLS FIRST
