-- Propósito : ordena las seis palancas del puente del plan al real de la utilidad, enero a setiembre de 2026.
-- Entradas  : la vista banca_puente de galeria.duckdb, que aplica las fórmulas de K8 de la spec.
-- Salidas   : una fila por paso del puente, del plan al real, con su orden y su valor en millones de soles.
WITH Utilidad AS (
    SELECT SUM(pln.Monto) AS Plan
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND rub.Tipo = 'Resultado'
        AND pln.IdFecha BETWEEN 20260101 AND 20260901
)

SELECT
    1 AS Orden
    , 'plan' AS Paso
    , utl.Plan AS Valor
FROM Utilidad AS utl
UNION ALL
SELECT
    2 AS Orden
    , 'volumen' AS Paso
    , Volumen AS Valor
FROM banca_puente
UNION ALL
SELECT
    3 AS Orden
    , 'mix' AS Paso
    , Mix AS Valor
FROM banca_puente
UNION ALL
SELECT
    4 AS Orden
    , 'tasa' AS Paso
    , Tasa AS Valor
FROM banca_puente
UNION ALL
SELECT
    5 AS Orden
    , 'riesgo' AS Paso
    , Riesgo AS Valor
FROM banca_puente
UNION ALL
SELECT
    6 AS Orden
    , 'gastos' AS Paso
    , Gastos AS Valor
FROM banca_puente
UNION ALL
SELECT
    7 AS Orden
    , 'otros' AS Paso
    , Otros AS Valor
FROM banca_puente
UNION ALL
SELECT
    8 AS Orden
    , 'real' AS Paso
    , utl.Plan + pnt.BrechaUtilidad AS Valor
FROM Utilidad AS utl
CROSS JOIN banca_puente AS pnt
