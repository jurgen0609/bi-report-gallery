-- Propósito : las cifras que salen de la simulación, C11 y C12, caen en el rango firmado.
-- Entradas  : mineria_cifras y generadores/mineria/manifiesto.json.
-- Salidas   : una fila por cifra fuera de su rango; sin filas, la prueba pasa.
WITH Manifiesto AS (
    SELECT CAST(content AS JSON) -> 'rangos' AS Rangos
    FROM READ_TEXT('{{ var("ruta_generadores") }}/mineria/manifiesto.json')
)

, Rango AS (
    SELECT
        cod.Codigo
        , CAST(JSON_EXTRACT_STRING(man.Rangos, '$.' || cod.Codigo || '.minimo') AS DECIMAL(38, 6)) AS Minimo
        , CAST(JSON_EXTRACT_STRING(man.Rangos, '$.' || cod.Codigo || '.maximo') AS DECIMAL(38, 6)) AS Maximo
    FROM Manifiesto AS man, UNNEST(JSON_KEYS(man.Rangos)) AS cod (Codigo)
)

SELECT
    rng.Codigo
    , rng.Minimo
    , rng.Maximo
    , cif.Valor
FROM Rango AS rng
LEFT JOIN {{ ref('mineria_cifras') }} AS cif
    ON rng.Codigo = cif.Codigo
WHERE cif.Valor IS NULL OR cif.Valor NOT BETWEEN rng.Minimo AND rng.Maximo
