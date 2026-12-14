-- Propósito : entrega el peso de cada variable en el modelo completo y en el de sensibilidad (D35).
-- Entradas  : datos/educacion/modelo/peso.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_peso.parquet; una fila por modelo y variable.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_peso.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Modelo
    , Variable
    , Peso
FROM {{ source('educacion_modelo', 'peso') }}
ORDER BY Modelo, Variable
