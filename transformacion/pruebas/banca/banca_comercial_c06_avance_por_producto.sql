-- Propósito : exige la cifra C6 firmada de Comercial: el avance de la S39 por producto.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c06_avance_s39_empresas_pct', 76.0)
    , ('c06_avance_s39_mype_pct', 97.8)
    , ('c06_avance_s39_consumo_pct', 94.5)
    , ('c06_avance_s39_hipotecario_pct', 86.7)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras_comercial') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
