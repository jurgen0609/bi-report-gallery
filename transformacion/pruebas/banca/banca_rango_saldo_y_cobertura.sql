-- Propósito : el crecimiento mensual del saldo y la cobertura caen en los rangos del BCRP.
-- Entradas  : banca_hecho_cartera y generadores/banca/manifiesto.json.
-- Salidas   : una fila por mes fuera de rango; sin filas, la prueba pasa.
WITH Mensual AS (
    SELECT
        IdFecha
        , SUM(Saldo) AS Saldo
        , SUM(SaldoProvisiones) AS Provisiones
        , SUM(Saldo) FILTER (WHERE Estado IN ('Vencido', 'Judicial')) AS Atrasada
    FROM {{ ref('banca_hecho_cartera') }}
    GROUP BY IdFecha
)

, Medida AS (
    SELECT
        IdFecha
        , ROUND((Saldo / LAG(Saldo) OVER (ORDER BY IdFecha) - 1) * 100, 2) AS Crecimiento
        , Provisiones / Atrasada * 100 AS Cobertura
    FROM Mensual
)

, Rango AS (
    SELECT
        CAST(JSON_EXTRACT_STRING(content, '$.rangos.crecimiento_mensual.minimo') AS DOUBLE) AS CrecimientoMinimo
        , CAST(JSON_EXTRACT_STRING(content, '$.rangos.crecimiento_mensual.maximo') AS DOUBLE) AS CrecimientoMaximo
        , CAST(JSON_EXTRACT_STRING(content, '$.rangos.cobertura.minimo') AS DOUBLE) AS CoberturaMinima
        , CAST(JSON_EXTRACT_STRING(content, '$.rangos.cobertura.maximo') AS DOUBLE) AS CoberturaMaxima
    FROM READ_TEXT('{{ var("ruta_generadores") }}/banca/manifiesto.json')
)

SELECT
    med.IdFecha
    , med.Crecimiento
    , med.Cobertura
FROM Medida AS med
CROSS JOIN Rango AS rng
WHERE
    med.Crecimiento NOT BETWEEN rng.CrecimientoMinimo AND rng.CrecimientoMaximo
    OR med.Cobertura IS NULL
    OR med.Cobertura NOT BETWEEN rng.CoberturaMinima AND rng.CoberturaMaxima
