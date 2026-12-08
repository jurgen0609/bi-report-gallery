-- Propósito : la tasa ponderada de cada producto cae en el rango de sus series del BCRP.
-- Entradas  : banca_hecho_desembolso y generadores/banca/manifiesto.json.
-- Salidas   : una fila por producto fuera de rango; sin filas, la prueba pasa.
WITH Tasa AS (
    SELECT
        IdProducto
        , SUM(TasaEfectivaAnual * Monto) / SUM(Monto) AS Tasa
    FROM {{ ref('banca_hecho_desembolso') }}
    GROUP BY IdProducto
)

, Rango AS (
    SELECT
        tas.IdProducto
        , tas.Tasa
        , CAST(JSON_EXTRACT_STRING(
            man.content, '$.rangos.tasa_producto[' || (tas.IdProducto - 1) || '].minimo'
        ) AS DOUBLE) AS Minimo
        , CAST(JSON_EXTRACT_STRING(
            man.content, '$.rangos.tasa_producto[' || (tas.IdProducto - 1) || '].maximo'
        ) AS DOUBLE) AS Maximo
    FROM Tasa AS tas
    CROSS JOIN READ_TEXT('{{ var("ruta_generadores") }}/banca/manifiesto.json') AS man
)

SELECT
    IdProducto
    , Tasa
    , Minimo
    , Maximo
FROM Rango
WHERE
    Minimo IS NULL
    OR Tasa NOT BETWEEN Minimo AND Maximo
