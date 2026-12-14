-- Propósito : entrega la probabilidad media y la tasa real por decil de probabilidad.
-- Entradas  : datos/educacion/modelo/calibracion.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_calibracion.parquet; una fila por decil.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_calibracion.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Decil
    , Alumnos
    , ProbabilidadMedia
    , TasaReal
FROM {{ source('educacion_modelo', 'calibracion') }}
ORDER BY Decil
