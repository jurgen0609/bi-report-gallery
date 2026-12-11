-- Propósito : exige la cifra C5 firmada de Comercial: el avance de la S39 por zona.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c05_avance_s39_centro_pct', 61.0)
    , ('c05_avance_s39_lima_centro_pct', 82.1)
    , ('c05_avance_s39_lima_norte_pct', 84.4)
    , ('c05_avance_s39_sur_pct', 86.7)
    , ('c05_avance_s39_lima_sur_y_este_pct', 98.4)
    , ('c05_avance_s39_norte_pct', 104.5)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
