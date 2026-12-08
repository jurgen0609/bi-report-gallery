-- Propósito : cifra C11, filas y monto de los desembolsos iguales en dbt y en el manifiesto.
-- Entradas  : banca_hecho_desembolso y generadores/banca/manifiesto.json.
-- Salidas   : una fila si las filas o el monto difieren; sin filas, la prueba pasa.
WITH Manifiesto AS (
    SELECT
        CAST(JSON_EXTRACT_STRING(
            content, '$.totales.c11_desembolsos_filas_ene_set_2026.valor'
        ) AS BIGINT) AS Filas
        , CAST(JSON_EXTRACT_STRING(
            content, '$.totales.c11_desembolsos_monto_ene_set_2026.valor'
        ) AS DECIMAL(18, 4)) AS Monto
    FROM READ_TEXT('{{ var("ruta_generadores") }}/banca/manifiesto.json')
)

, Calculado AS (
    SELECT
        COUNT(*) AS Filas
        , SUM(Monto) AS Monto
    FROM {{ ref('banca_hecho_desembolso') }}
    WHERE IdFecha BETWEEN 20260101 AND 20260930
)

SELECT
    man.Filas AS FilasManifiesto
    , cal.Filas AS FilasSql
    , man.Monto AS MontoManifiesto
    , cal.Monto AS MontoSql
FROM Manifiesto AS man
CROSS JOIN Calculado AS cal
WHERE
    cal.Filas IS DISTINCT FROM man.Filas
    OR cal.Monto IS DISTINCT FROM man.Monto
