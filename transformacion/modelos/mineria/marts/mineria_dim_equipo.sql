-- Propósito : entrega las palas y los camiones.
-- Entradas  : datos/mineria/equipo.parquet.
-- Salidas   : gold/mineria/dim_equipo.parquet; una fila por equipo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_equipo.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdEquipo
    , CodigoEquipo
    , Tipo
    , Material
    , CapacidadNominalT
FROM {{ source('mineria', 'equipo') }}
ORDER BY IdEquipo
