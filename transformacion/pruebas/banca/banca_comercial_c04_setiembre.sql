-- Propósito : exige la cifra C4 de Comercial: setiembre de 2026 cerrado.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c04_desembolsos_set_2026', 1660.1)
    , ('c04_meta_set_2026', 1748.6)
    , ('c04_avance_set_2026_pct', 94.9)
    , ('c04_operaciones_set_2026', 56820)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
