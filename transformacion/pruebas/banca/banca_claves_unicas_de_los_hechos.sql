-- Propósito : cada hecho agregado tiene una sola fila por su grano.
-- Entradas  : los hechos de cartera, resultado, plan y patrimonio.
-- Salidas   : una fila por clave repetida; sin filas, la prueba pasa.
SELECT
    'cartera' AS Hecho
    , IdFecha
    , COUNT(*) AS Filas
FROM {{ ref('banca_hecho_cartera') }}
GROUP BY IdFecha, IdAgencia, IdEjecutivo, IdProducto, IdSegmento, Estado
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'resultado' AS Hecho
    , IdFecha
    , COUNT(*) AS Filas
FROM {{ ref('banca_hecho_resultado') }}
GROUP BY IdFecha, IdAgencia, IdProducto, IdRubro
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'plan' AS Hecho
    , IdFecha
    , COUNT(*) AS Filas
FROM {{ ref('banca_hecho_plan') }}
GROUP BY IdFecha, IdAgencia, IdProducto, IdRubro, IdEscenario
HAVING COUNT(*) > 1
UNION ALL
SELECT
    'patrimonio' AS Hecho
    , IdFecha
    , COUNT(*) AS Filas
FROM {{ ref('banca_hecho_patrimonio') }}
GROUP BY IdFecha, IdEscenario
HAVING COUNT(*) > 1
