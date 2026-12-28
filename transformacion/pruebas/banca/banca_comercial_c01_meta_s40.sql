-- Propósito : exige la cifra C1 de Comercial: la meta de la S40 y sus partes de setiembre y octubre.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c01_meta_s40', 409.4)
    , ('c01_meta_s40_setiembre', 238.44)
    , ('c01_meta_s40_octubre', 170.95)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
