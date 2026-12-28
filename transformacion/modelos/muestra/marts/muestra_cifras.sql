-- Propósito : calcula en SQL las cifras de control de la muestra.
-- Entradas  : muestra_hecho_venta.
-- Salidas   : la vista muestra_cifras; una fila por cifra.
SELECT
    'cantidad_ventas' AS Codigo
    , CAST(COUNT(*) AS DECIMAL(38, 6)) AS Valor
FROM {{ ref('muestra_hecho_venta') }}
UNION ALL
SELECT
    'monto_ventas' AS Codigo
    , CAST(SUM(MontoVenta) AS DECIMAL(38, 6)) AS Valor
FROM {{ ref('muestra_hecho_venta') }}
