-- Propósito : entrega la predicción de cada alumno de la cohorte de prueba, al corte.
-- Entradas  : datos/educacion/modelo/prediccion.parquet, de ml/desercion.
-- Salidas   : gold/educacion/hecho_prediccion.parquet; una fila por alumno.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/hecho_prediccion.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdAlumno
    , Probabilidad
    , Puesto
    , EnCapacidad
    , MarcaRegla
    , PuestoRegla
    , EnCapacidadRegla
    , Abandona
    , MetodoLista
FROM {{ source('educacion_modelo', 'prediccion') }}
ORDER BY IdAlumno
