-- Propósito : expone los supuestos del embudo de cada producto.
-- Entradas  : datos/banca/parametro_solicitud.parquet.
-- Salidas   : la vista stg_banca_parametro_solicitud; una fila por producto.
SELECT
    IdProducto
    , AprobacionPct2025
    , AprobacionPct2026
    , DesistidasPct
    , ConversionPct
    , RespuestaMinimaDias
    , RespuestaMaximaDias
    , EstandarDias
    , DentroEstandarPct2025
    , DentroEstandarPct2026
    , DesembolsoMinimoDias
    , DesembolsoMaximoDias
FROM {{ source('banca', 'parametro_solicitud') }}
