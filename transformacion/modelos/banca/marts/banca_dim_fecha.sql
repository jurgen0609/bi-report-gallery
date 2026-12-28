-- Propósito : entrega la dimensión de fechas, con la marca de día hábil del banco.
-- Entradas  : datos/banca/calendario.parquet.
-- Salidas   : gold/banca/dim_fecha.parquet; una fila por día.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_fecha.parquet',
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
    , EsDiaHabil
FROM {{ source('banca', 'calendario') }}
ORDER BY IdFecha
