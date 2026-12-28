-- Propósito : exige la cifra C6 de Comercial: el avance de la S39 por producto.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c06_avance_s39_empresas_pct', 76.0)
    , ('c06_avance_s39_mype_pct', 97.8)
    , ('c06_avance_s39_consumo_pct', 94.5)
    , ('c06_avance_s39_hipotecario_pct', 86.7)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
