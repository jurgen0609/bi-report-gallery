-- Propósito : entrega el plan horario tal como se aprobó.
-- Entradas  : stg_mineria_plan_hora.
-- Salidas   : gold/mineria/hecho_plan_hora.parquet; una fila por turno, hora y pala.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/hecho_plan_hora.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdTurno
    , IdHora
    , IdPala
    , Toneladas
FROM {{ ref('stg_mineria_plan_hora') }}
ORDER BY IdTurno, IdHora, IdPala
