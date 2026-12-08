-- Propósito : la línea de cierre del resultado no explica la brecha entre la utilidad real y la planeada.
-- Entradas  : los hechos de resultado y plan, la dimensión de rubros y banca_puente.
-- Salidas   : una fila si explica más del 10 % de la brecha; sin filas, la prueba pasa.
WITH Cierre AS (
    SELECT SUM(res.Monto) AS Monto
    FROM {{ ref('banca_hecho_resultado') }} AS res
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON res.IdRubro = rub.IdRubro
    WHERE
        rub.CodigoRubro = 'otros_ingresos_gastos'
        AND res.IdFecha BETWEEN 20260101 AND 20260901
    UNION ALL
    SELECT -SUM(pln.Monto) AS Monto
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        rub.CodigoRubro = 'otros_ingresos_gastos'
        AND pln.IdEscenario = 2
        AND pln.IdFecha BETWEEN 20260101 AND 20260901
)

, Diferencia AS (
    SELECT SUM(Monto) AS Monto
    FROM Cierre
)

SELECT
    dif.Monto AS DiferenciaDeCierre
    , pte.BrechaUtilidad
FROM Diferencia AS dif
CROSS JOIN {{ ref('banca_puente') }} AS pte
WHERE ABS(dif.Monto) > 0.1 * ABS(pte.BrechaUtilidad)
