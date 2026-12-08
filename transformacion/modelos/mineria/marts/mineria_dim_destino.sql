-- Propósito : entrega los destinos con el acarreo estándar de su rampa.
-- Entradas  : datos/mineria/destino.parquet.
-- Salidas   : gold/mineria/dim_destino.parquet; una fila por destino.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_destino.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdDestino
    , NombreDestino
    , Rampa
    , AcarreoEstandarMinutos
FROM {{ source('mineria', 'destino') }}
ORDER BY IdDestino
