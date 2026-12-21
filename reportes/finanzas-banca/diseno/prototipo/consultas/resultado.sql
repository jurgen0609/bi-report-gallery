-- Propósito : arma el estado de resultados de enero a cada mes de cierre del año de corte, del banco y de cada
--             producto, con año anterior, plan y real.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, y las dimensiones de fechas,
--             productos y rubros).
-- Salidas   : una fila por mes de cierre, producto y línea del estado de resultados, en su orden y con su signo;
--             Producto vacío es el banco. Un producto no lleva lo que está en «Sin producto» (gastos centrales,
--             otros ingresos e impuesto), así que su última línea es su contribución. Los totales suman las líneas
--             que los preceden. Montos en millones de soles.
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

-- Restar 10000 a un IdFecha retrocede un año: el año anterior va del mismo enero al mismo mes.
, Movimiento AS (
    SELECT
        cor.Mes
        , res.IdProducto
        , res.IdRubro
        , CASE WHEN res.IdFecha >= cor.IdInicio THEN res.Monto END AS Ejecutado
        , CASE WHEN res.IdFecha < cor.IdInicio THEN res.Monto END AS AnioAnterior
        , NULL AS Plan
    FROM Corte AS cor
    INNER JOIN banca_hecho_resultado AS res
        ON
            res.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
            OR res.IdFecha BETWEEN cor.IdInicio - 10000 AND cor.IdCierre - 10000
    UNION ALL
    SELECT
        cor.Mes
        , pln.IdProducto
        , pln.IdRubro
        , NULL AS Ejecutado
        , NULL AS AnioAnterior
        , pln.Monto AS Plan
    FROM Corte AS cor
    INNER JOIN banca_hecho_plan AS pln
        ON pln.IdFecha BETWEEN cor.IdInicio AND cor.IdCierre
    WHERE pln.IdEscenario = 2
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

, Productos AS (
    SELECT DISTINCT Producto
    FROM Nivel
)

, Marco AS (
    SELECT
        cor.Mes
        , niv.Producto
        , rub.IdRubro
        , rub.NombreRubro
        , rub.EsTotal
        , rub.Signo
    FROM Corte AS cor
    CROSS JOIN Productos AS niv
    CROSS JOIN banca_dim_rubro AS rub
    WHERE rub.Tipo = 'Resultado'
)

, PorRubro AS (
    SELECT
        mov.Mes
        , niv.Producto
        , mov.IdRubro
        , SUM(mov.AnioAnterior) AS AnioAnterior
        , SUM(mov.Plan) AS Plan
        , SUM(mov.Ejecutado) AS Ejecutado
    FROM Movimiento AS mov
    INNER JOIN Nivel AS niv
        ON mov.IdProducto = niv.IdProducto
    GROUP BY ALL
)

, Linea AS (
    SELECT
        mrc.Mes
        , mrc.Producto
        , mrc.IdRubro
        , mrc.NombreRubro
        , mrc.EsTotal
        , mrc.Signo
        , COALESCE(prb.AnioAnterior, 0) AS AnioAnterior
        , COALESCE(prb.Plan, 0) AS Plan
        , COALESCE(prb.Ejecutado, 0) AS Ejecutado
    FROM Marco AS mrc
    LEFT JOIN PorRubro AS prb
        ON
            mrc.Mes = prb.Mes
            AND mrc.IdRubro = prb.IdRubro
            AND mrc.Producto IS NOT DISTINCT FROM prb.Producto
)

SELECT
    Mes
    , Producto
    , IdRubro AS Orden
    , NombreRubro AS Rubro
    , EsTotal
    , Signo
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN AnioAnterior END) OVER (
                PARTITION BY Mes, Producto ORDER BY IdRubro ROWS UNBOUNDED PRECEDING
            )
        ELSE AnioAnterior
    END AS AnioAnterior
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN Plan END) OVER (
                PARTITION BY Mes, Producto ORDER BY IdRubro ROWS UNBOUNDED PRECEDING
            )
        ELSE Plan
    END AS Plan
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN Ejecutado END) OVER (
                PARTITION BY Mes, Producto ORDER BY IdRubro ROWS UNBOUNDED PRECEDING
            )
        ELSE Ejecutado
    END AS Ejecutado
FROM Linea
ORDER BY
    Mes
    , Producto NULLS FIRST
    , Orden
