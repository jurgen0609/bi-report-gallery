-- Propósito : exige la cifra C8 firmada de Comercial: las colocaciones a setiembre de 2026 contra su meta.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c08_colocaciones_set_2026', 39716.97)
    , ('c08_meta_colocaciones_set_2026', 39200.00)
    , ('c08_avance_colocaciones_pct', 101.3)
    , ('c08_avance_agencia_minimo_pct', 97.0)
    , ('c08_avance_agencia_maximo_pct', 106.2)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
