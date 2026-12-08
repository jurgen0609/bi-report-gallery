-- Propósito : el ROE del año 2025 cae en el rango de la serie anual del BCRP.
-- Entradas  : los hechos de resultado y patrimonio y generadores/banca/manifiesto.json.
-- Salidas   : una fila si el ROE queda fuera de rango; sin filas, la prueba pasa.
WITH Utilidad AS (
    SELECT SUM(Monto) AS Monto
    FROM {{ ref('banca_hecho_resultado') }}
    WHERE IdFecha BETWEEN 20250101 AND 20251201
)

-- Patrimonio promedio: los trece cierres de diciembre de 2024 a diciembre de 2025.
, Patrimonio AS (
    SELECT AVG(PatrimonioCierre) AS Promedio
    FROM {{ ref('banca_hecho_patrimonio') }}
    WHERE
        IdEscenario = 1
        AND IdFecha BETWEEN 20241201 AND 20251201
)

, Rango AS (
    SELECT
        CAST(JSON_EXTRACT_STRING(content, '$.rangos.roe_anual.minimo') AS DOUBLE) AS Minimo
        , CAST(JSON_EXTRACT_STRING(content, '$.rangos.roe_anual.maximo') AS DOUBLE) AS Maximo
    FROM READ_TEXT('{{ var("ruta_generadores") }}/banca/manifiesto.json')
)

SELECT
    rng.Minimo
    , rng.Maximo
    , utl.Monto / pat.Promedio * 100 AS Roe
FROM Utilidad AS utl
CROSS JOIN Patrimonio AS pat
CROSS JOIN Rango AS rng
WHERE utl.Monto / pat.Promedio * 100 NOT BETWEEN rng.Minimo AND rng.Maximo
