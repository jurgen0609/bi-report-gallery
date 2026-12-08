-- Propósito : exige las cifras C7 firmadas del plan aprobado.
-- Entradas  : banca_cifras.
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
WITH Firmada (Codigo, Valor) AS (
    VALUES
    ('c07_utilidad_pl_ene_set_2026', 1190.00)
    , ('c07_colocaciones_pl_set_2026', 39200.00)
    , ('c07_morosidad_pl_pct', 2.50)
    , ('c07_eficiencia_pl_pct', 42.00)
    , ('c07_utilidad_pl_2026', 1620.00)
    , ('c07_utilidad_pl_2025', 1380.00)
)

SELECT
    fir.Codigo
    , fir.Valor AS ValorFirmado
    , cif.Valor AS ValorSql
FROM Firmada AS fir
LEFT JOIN {{ ref('banca_cifras') }} AS cif
    ON fir.Codigo = cif.Codigo
WHERE cif.Valor IS DISTINCT FROM fir.Valor
