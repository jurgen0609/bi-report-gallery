-- Propósito : exige la cifra C3 de Comercial: la S40 al corte contra su meta a la fecha.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c03_desembolsos_s40', 227.2)
    , ('c03_meta_a_la_fecha_s40', 238.4)
    , ('c03_avance_s40_pct', 95.3)
    , ('c03_operaciones_s40', 7700)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
