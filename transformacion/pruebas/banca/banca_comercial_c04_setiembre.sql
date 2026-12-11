-- Propósito : exige la cifra C4 firmada de Comercial: setiembre de 2026 cerrado.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c04_desembolsos_set_2026', 1660.1)
    , ('c04_meta_set_2026', 1748.6)
    , ('c04_avance_set_2026_pct', 94.9)
    , ('c04_operaciones_set_2026', 56820)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
