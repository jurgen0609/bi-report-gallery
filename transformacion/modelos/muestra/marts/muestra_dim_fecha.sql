-- Propósito : entrega la dimensión de fechas del reporte de muestra.
-- Entradas  : datos/muestra/calendario.parquet.
-- Salidas   : gold/muestra/dim_fecha.parquet; una fila por día.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/muestra/dim_fecha.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdFecha
    , Fecha
    , Anio
    , NumeroMes
    , NombreMes
    , NumeroDiaSemana
    , NombreDia
    , PrimerDiaMes
FROM {{ source('muestra', 'calendario') }}
ORDER BY IdFecha
