-- Propósito : entrega los intervalos de estado de cada equipo.
-- Entradas  : stg_mineria_estado.
-- Salidas   : gold/mineria/hecho_estado.parquet; una fila por intervalo de un equipo.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_estado.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdTurno
    , IdEquipo
    , IdCategoria
    , IdCausa
    , Lugar
    , FechaHoraInicio
    , FechaHoraFin
    , FechaHoraFinPrevisto
    , Minutos
FROM {{ ref('stg_mineria_estado') }}
ORDER BY IdTurno, IdEquipo, FechaHoraInicio
