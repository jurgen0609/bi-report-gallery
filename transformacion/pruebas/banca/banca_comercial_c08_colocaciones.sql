-- Propósito : exige la cifra C8 de Comercial: las colocaciones a setiembre de 2026 contra su meta.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c08_colocaciones_set_2026', 39716.97)
    , ('c08_meta_colocaciones_set_2026', 39200.00)
    , ('c08_avance_colocaciones_pct', 101.3)
    , ('c08_avance_agencia_minimo_pct', 97.0)
    , ('c08_avance_agencia_maximo_pct', 106.2)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM esp.Valor
