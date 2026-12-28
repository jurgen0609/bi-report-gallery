-- Propósito : cifra C10, las seis palancas suman la utilidad real menos la planeada.
-- Entradas  : banca_puente y banca_cifras.
-- Salidas   : una fila si la identidad no cierra; sin filas, la prueba pasa.
-- Las palancas salen de divisiones en coma flotante: la identidad se compara a un millonésimo.
WITH Brecha AS (
    SELECT
        MAX(Valor) FILTER (WHERE Codigo = 'c01_utilidad_ac_ene_set_2026')
        - MAX(Valor) FILTER (WHERE Codigo = 'c07_utilidad_pl_ene_set_2026') AS Utilidad
    FROM {{ ref('banca_cifras') }}
)

SELECT
    brc.Utilidad
    , pte.Volumen + pte.Mix + pte.Tasa + pte.Riesgo + pte.Gastos + pte.Otros AS SumaPalancas
FROM {{ ref('banca_puente') }} AS pte
CROSS JOIN Brecha AS brc
WHERE
    ABS(pte.Volumen + pte.Mix + pte.Tasa + pte.Riesgo + pte.Gastos + pte.Otros - brc.Utilidad) > 0.000001
    OR ABS(pte.BrechaUtilidad - brc.Utilidad) > 0.000001
