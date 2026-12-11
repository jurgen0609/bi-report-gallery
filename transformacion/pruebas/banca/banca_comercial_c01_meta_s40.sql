-- Propósito : exige la cifra C1 firmada de Comercial: la meta de la S40 y sus partes de setiembre y octubre.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c01_meta_s40', 409.4)
    , ('c01_meta_s40_setiembre', 238.44)
    , ('c01_meta_s40_octubre', 170.95)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
