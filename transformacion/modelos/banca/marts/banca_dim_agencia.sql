-- Propósito : entrega la dimensión de agencias del banco.
-- Entradas  : datos/banca/agencia.parquet.
-- Salidas   : gold/banca/dim_agencia.parquet; una fila por agencia, más la sede central.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/banca/dim_agencia.parquet',
    options={'compression': 'zstd'}
) }}

SELECT
    IdAgencia
    , CodigoAgencia
    , NombreAgencia
    , Zona
    , OrdenZona
    , EsSede
FROM {{ source('banca', 'agencia') }}
ORDER BY IdAgencia
