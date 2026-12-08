-- Propósito : arma el estado de resultados de enero a setiembre con año anterior, plan y real.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado y plan, y rubros).
-- Salidas   : una fila por línea del estado de resultados, en su orden y con su signo; los totales suman
--             las líneas que los preceden. Montos en millones de soles.
WITH Movimiento AS (
    SELECT
        IdRubro
        , CASE WHEN IdFecha BETWEEN 20260101 AND 20260901 THEN Monto END AS Ejecutado
        , CASE WHEN IdFecha BETWEEN 20250101 AND 20250901 THEN Monto END AS AnioAnterior
        , NULL AS Plan
    FROM banca_hecho_resultado
    UNION ALL
    SELECT
        IdRubro
        , NULL AS Ejecutado
        , NULL AS AnioAnterior
        , Monto AS Plan
    FROM banca_hecho_plan
    WHERE
        IdEscenario = 2
        AND IdFecha BETWEEN 20260101 AND 20260901
)

, PorRubro AS (
    SELECT
        rub.IdRubro
        , rub.NombreRubro
        , rub.EsTotal
        , rub.Signo
        , COALESCE(SUM(mov.AnioAnterior), 0) AS AnioAnterior
        , COALESCE(SUM(mov.Plan), 0) AS Plan
        , COALESCE(SUM(mov.Ejecutado), 0) AS Ejecutado
    FROM banca_dim_rubro AS rub
    LEFT JOIN Movimiento AS mov
        ON rub.IdRubro = mov.IdRubro
    WHERE rub.Tipo = 'Resultado'
    GROUP BY
        rub.IdRubro
        , rub.NombreRubro
        , rub.EsTotal
        , rub.Signo
)

SELECT
    IdRubro AS Orden
    , NombreRubro AS Rubro
    , EsTotal
    , Signo
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN AnioAnterior END) OVER (
                ORDER BY IdRubro ROWS UNBOUNDED PRECEDING
            )
        ELSE AnioAnterior
    END AS AnioAnterior
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN Plan END) OVER (ORDER BY IdRubro ROWS UNBOUNDED PRECEDING)
        ELSE Plan
    END AS Plan
    , CASE
        WHEN EsTotal
            THEN SUM(CASE WHEN NOT EsTotal THEN Ejecutado END) OVER (ORDER BY IdRubro ROWS UNBOUNDED PRECEDING)
        ELSE Ejecutado
    END AS Ejecutado
FROM PorRubro
ORDER BY Orden
