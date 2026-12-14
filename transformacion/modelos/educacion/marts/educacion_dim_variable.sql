-- Propósito : entrega la ficha de cada variable del modelo: etiqueta, frase, clase y familia (D38).
-- Entradas  : datos/educacion/modelo/variable.parquet, de ml/desercion.
-- Salidas   : gold/educacion/dim_variable.parquet; una fila por variable.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/dim_variable.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    Variable
    , Etiqueta
    , Frase
    , Atendible
    , Familia
FROM {{ source('educacion_modelo', 'variable') }}
ORDER BY Variable
