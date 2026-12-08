-- Propósito : entrega las horas del turno, que son también las horas de corte.
-- Entradas  : datos/mineria/hora.parquet.
-- Salidas   : gold/mineria/dim_hora.parquet; una fila por hora del turno.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_hora.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdHora
    , HoraTurnoA
    , CorteTurnoA
    , HoraTurnoB
    , CorteTurnoB
FROM {{ source('mineria', 'hora') }}
ORDER BY IdHora
