-- Propósito : entrega las razones de cada alumno, con su texto y su clase (D36).
-- Entradas  : datos/educacion/modelo/razon.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_razon.parquet; una fila por alumno y orden de razón.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_razon.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdAlumno
    , Orden
    , Variable
    , Aporte
    , Texto
    , Atendible
FROM {{ source('educacion_modelo', 'razon') }}
ORDER BY IdAlumno, Orden
