-- Propósito : exige la cifra C2 de Comercial: la S39 de 2026 contra su meta y contra la S39 de 2025.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c02_desembolsos_s39', 347.6)
    , ('c02_meta_s39', 397.4)
    , ('c02_avance_s39_pct', 87.5)
    , ('c02_operaciones_s39', 12924)
    , ('c02_desembolsos_s39_2025', 376.1)
    , ('c02_variacion_py_s39_pct', -7.6)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
