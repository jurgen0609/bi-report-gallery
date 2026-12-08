-- Propósito : entrega los turnos del período.
-- Entradas  : datos/mineria/turno.parquet.
-- Salidas   : gold/mineria/dim_turno.parquet; una fila por turno.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_turno.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdTurno
    , Fecha
    , Letra
    , NombreTurno
    , FechaHoraInicio
    , FechaHoraFin
    , EsReferencia
FROM {{ source('mineria', 'turno') }}
ORDER BY IdTurno
