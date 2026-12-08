-- Propósito : calcula la morosidad de cada producto a setiembre de 2026 contra su plan y el año anterior.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de cartera y plan, productos y rubros).
-- Salidas   : una fila por producto con cartera, con la morosidad real, del plan y del año anterior en
--             porcentaje de la cartera atrasada sobre las colocaciones.
WITH Ejecutado AS (
    SELECT
        IdProducto
        , SUM(Saldo) FILTER (WHERE IdFecha = 20260901 AND Estado IN ('Vencido', 'Judicial')) AS Atrasada
        , SUM(Saldo) FILTER (WHERE IdFecha = 20260901) AS Colocaciones
        , SUM(Saldo) FILTER (
            WHERE IdFecha = 20250901 AND Estado IN ('Vencido', 'Judicial')
        ) AS AtrasadaPrevia
        , SUM(Saldo) FILTER (WHERE IdFecha = 20250901) AS ColocacionesPrevias
    FROM banca_hecho_cartera
    GROUP BY IdProducto
)

, Plan AS (
    SELECT
        pln.IdProducto
        , SUM(pln.Monto) FILTER (WHERE rub.CodigoRubro = 'meta_saldo_atrasada') AS Atrasada
        , SUM(pln.Monto) FILTER (WHERE rub.CodigoRubro = 'meta_saldo_colocaciones') AS Colocaciones
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND pln.IdFecha = 20260901
    GROUP BY pln.IdProducto
)

SELECT
    prd.IdProducto AS Orden
    , prd.NombreProducto AS Producto
    , 100 * rea.Atrasada / rea.Colocaciones AS Ejecutado
    , 100 * pln.Atrasada / pln.Colocaciones AS Plan
    , 100 * rea.AtrasadaPrevia / rea.ColocacionesPrevias AS AnioAnterior
FROM Ejecutado AS rea
INNER JOIN Plan AS pln
    ON rea.IdProducto = pln.IdProducto
INNER JOIN banca_dim_producto AS prd
    ON rea.IdProducto = prd.IdProducto
ORDER BY Orden
