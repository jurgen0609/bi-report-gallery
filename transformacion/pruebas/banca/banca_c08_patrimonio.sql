-- Propósito : exige el patrimonio de la cifra C8 y los saldos y dividendos de los que sale.
-- Entradas  : banca_hecho_patrimonio.
-- Salidas   : una fila por valor que falta o no coincide; sin filas, la prueba pasa.
WITH Firmado (IdFecha, Concepto, Valor) AS (
    VALUES
    (20241201, 'patrimonio', 7809.08)
    , (20250301, 'dividendo', 523.79)
    , (20251201, 'patrimonio', 8700.00)
    , (20260301, 'dividendo', 707.36)
    , (20260901, 'patrimonio', 9230.25)
)

, Calculado AS (
    SELECT
        IdFecha
        , 'patrimonio' AS Concepto
        , PatrimonioCierre AS Valor
    FROM {{ ref('banca_hecho_patrimonio') }}
    WHERE IdEscenario = 1
    UNION ALL
    SELECT
        IdFecha
        , 'dividendo' AS Concepto
        , Dividendo AS Valor
    FROM {{ ref('banca_hecho_patrimonio') }}
    WHERE IdEscenario = 1
)

SELECT
    fir.IdFecha
    , fir.Concepto
    , fir.Valor AS ValorFirmado
    , cal.Valor AS ValorSql
FROM Firmado AS fir
LEFT JOIN Calculado AS cal
    ON
        fir.IdFecha = cal.IdFecha
        AND fir.Concepto = cal.Concepto
WHERE cal.Valor IS DISTINCT FROM fir.Valor
