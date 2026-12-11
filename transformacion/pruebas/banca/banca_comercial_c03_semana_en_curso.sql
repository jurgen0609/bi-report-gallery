-- Propósito : exige la cifra C3 firmada de Comercial: la S40 al corte contra su meta a la fecha.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c03_desembolsos_s40', 227.2)
    , ('c03_meta_a_la_fecha_s40', 238.4)
    , ('c03_avance_s40_pct', 95.3)
    , ('c03_operaciones_s40', 7700)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
