-- Propósito : hay 120 ejecutivos de empresa, 240 de pyme y 840 de personas (D14).
-- Entradas  : banca_dim_cartera_ejecutivo.
-- Salidas   : una fila por cartera con otra cantidad; sin filas, la prueba pasa.
WITH Esperado (Cartera, Ejecutivos) AS (
    VALUES
    ('Empresa', 120)
    , ('Pyme', 240)
    , ('Personas', 840)
)

, Conteo AS (
    SELECT
        Cartera
        , COUNT(*) AS Ejecutivos
    FROM {{ ref('banca_dim_cartera_ejecutivo') }}
    GROUP BY Cartera
)

SELECT
    esp.Cartera
    , cnt.Ejecutivos
FROM Esperado AS esp
LEFT JOIN Conteo AS cnt
    ON esp.Cartera = cnt.Cartera
WHERE esp.Ejecutivos IS DISTINCT FROM cnt.Ejecutivos
