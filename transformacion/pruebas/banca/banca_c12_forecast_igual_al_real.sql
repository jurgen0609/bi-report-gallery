-- Propósito : cifra C12, de enero a setiembre el forecast es el real en cada celda, rubro y meta.
-- Entradas  : los hechos de plan, resultado, cartera y desembolso, y la dimensión de rubros.
-- Salidas   : una fila por celda que difiere; sin filas, la prueba pasa.
WITH Rubro AS (
    SELECT
        IdRubro
        , CodigoRubro
    FROM {{ ref('banca_dim_rubro') }}
)

, Real AS (
    SELECT
        IdFecha
        , IdAgencia
        , IdProducto
        , IdRubro
        , Monto
    FROM {{ ref('banca_hecho_resultado') }}
    WHERE IdFecha BETWEEN 20260101 AND 20260901
    UNION ALL
    SELECT
        car.IdFecha
        , car.IdAgencia
        , car.IdProducto
        , rub.IdRubro
        , SUM(car.Saldo) AS Monto
    FROM {{ ref('banca_hecho_cartera') }} AS car
    INNER JOIN Rubro AS rub
        ON rub.CodigoRubro = 'meta_saldo_colocaciones'
    WHERE car.IdFecha BETWEEN 20260101 AND 20260901
    GROUP BY car.IdFecha, car.IdAgencia, car.IdProducto, rub.IdRubro
    UNION ALL
    SELECT
        car.IdFecha
        , car.IdAgencia
        , car.IdProducto
        , rub.IdRubro
        , SUM(car.Saldo) AS Monto
    FROM {{ ref('banca_hecho_cartera') }} AS car
    INNER JOIN Rubro AS rub
        ON rub.CodigoRubro = 'meta_saldo_atrasada'
    WHERE
        car.IdFecha BETWEEN 20260101 AND 20260901
        AND car.Estado IN ('Vencido', 'Judicial')
    GROUP BY car.IdFecha, car.IdAgencia, car.IdProducto, rub.IdRubro
    UNION ALL
    SELECT
        des.IdFecha // 100 * 100 + 1 AS IdFecha
        , des.IdAgencia
        , des.IdProducto
        , rub.IdRubro
        , SUM(des.Monto) AS Monto
    FROM {{ ref('banca_hecho_desembolso') }} AS des
    INNER JOIN Rubro AS rub
        ON rub.CodigoRubro = 'meta_desembolsos'
    WHERE des.IdFecha BETWEEN 20260101 AND 20260930
    GROUP BY des.IdFecha // 100, des.IdAgencia, des.IdProducto, rub.IdRubro
)

, Forecast AS (
    SELECT
        IdFecha
        , IdAgencia
        , IdProducto
        , IdRubro
        , Monto
    FROM {{ ref('banca_hecho_plan') }}
    WHERE
        IdEscenario = 3
        AND IdFecha BETWEEN 20260101 AND 20260901
)

SELECT
    rea.Monto AS MontoReal
    , fct.Monto AS MontoForecast
    , COALESCE(rea.IdFecha, fct.IdFecha) AS IdFecha
    , COALESCE(rea.IdAgencia, fct.IdAgencia) AS IdAgencia
    , COALESCE(rea.IdProducto, fct.IdProducto) AS IdProducto
    , COALESCE(rea.IdRubro, fct.IdRubro) AS IdRubro
FROM Real AS rea
FULL OUTER JOIN Forecast AS fct
    ON
        rea.IdFecha = fct.IdFecha
        AND rea.IdAgencia = fct.IdAgencia
        AND rea.IdProducto = fct.IdProducto
        AND rea.IdRubro = fct.IdRubro
-- Una celda ausente vale cero: los hechos no guardan filas sin monto.
WHERE COALESCE(rea.Monto, 0) <> COALESCE(fct.Monto, 0)
