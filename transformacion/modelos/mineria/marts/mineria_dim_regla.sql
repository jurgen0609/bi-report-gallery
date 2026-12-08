-- Propósito : entrega las reglas de la lista de acción.
-- Entradas  : datos/mineria/regla.parquet.
-- Salidas   : gold/mineria/dim_regla.parquet; una fila por regla.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_regla.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdRegla
    , CodigoRegla
    , Prioridad
    , Forma
    , Condicion
    , Accion
    , UmbralMinutos
    , UmbralCamiones
    , UmbralPorcentaje
FROM {{ source('mineria', 'regla') }}
ORDER BY IdRegla
