-- Propósito : cifra C13, las tasas de las cohortes maduras quedan cerca de su supuesto.
-- Entradas  : banca_tasas_embudo y stg_banca_parametro_solicitud.
-- Salidas   : una fila por producto y periodo fuera de tolerancia; sin filas, la prueba pasa.
SELECT
    tas.IdProducto
    , tas.Periodo
    , tas.AprobacionPct
    , tas.DesistimientoPct
    , tas.ConversionPct
    , tas.EnEstandarPct
FROM {{ ref('banca_tasas_embudo') }} AS tas
INNER JOIN {{ ref('stg_banca_parametro_solicitud') }} AS par
    ON tas.IdProducto = par.IdProducto
INNER JOIN {{ ref('banca_dim_producto') }} AS prd
    ON tas.IdProducto = prd.IdProducto
-- Empresas e Hipotecario tienen pocas operaciones: su tolerancia es de 1.5 puntos.
WHERE
    ABS(
        tas.AprobacionPct
        - CASE tas.Periodo WHEN '2025' THEN par.AprobacionPct2025 ELSE par.AprobacionPct2026 END
    ) > CASE WHEN prd.NombreProducto IN ('Empresas', 'Hipotecario') THEN 1.5 ELSE 1.0 END
    OR ABS(tas.DesistimientoPct - par.DesistidasPct)
    > CASE WHEN prd.NombreProducto IN ('Empresas', 'Hipotecario') THEN 1.5 ELSE 1.0 END
    OR ABS(tas.ConversionPct - par.ConversionPct)
    > CASE WHEN prd.NombreProducto IN ('Empresas', 'Hipotecario') THEN 1.5 ELSE 1.0 END
    OR ABS(
        tas.EnEstandarPct
        - CASE tas.Periodo
            WHEN '2025' THEN par.DentroEstandarPct2025
            ELSE par.DentroEstandarPct2026
        END
    ) > 2.0
