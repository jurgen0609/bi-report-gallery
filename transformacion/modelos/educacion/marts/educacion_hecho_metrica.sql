-- Propósito : entrega las métricas de cada modelo en validación y en la prueba (C15).
-- Entradas  : datos/educacion/modelo/metrica.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_metrica.parquet; una fila por modelo, métrica y muestra.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_metrica.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Modelo
    , Metrica
    , Muestra
    , Valor
FROM {{ source('educacion_modelo', 'metrica') }}
ORDER BY Modelo, Metrica, Muestra
