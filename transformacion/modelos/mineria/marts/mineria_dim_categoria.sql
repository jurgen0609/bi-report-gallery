-- Propósito : entrega la jerarquía de tiempos de GMG.
-- Entradas  : datos/mineria/categoria.parquet.
-- Salidas   : gold/mineria/dim_categoria.parquet; una fila por categoría.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/mineria/dim_categoria.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdCategoria
    , NombreCategoria
    , IdCategoriaPadre
    , Nivel
    , IdCategoria AS Orden
    , EsProgramado
    , EsDisponible
    , EsOperativo
    , EsTrabajo
FROM {{ source('mineria', 'categoria') }}
ORDER BY IdCategoria
