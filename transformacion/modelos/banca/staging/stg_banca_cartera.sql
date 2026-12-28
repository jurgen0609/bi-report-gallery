-- Propósito : expone el hecho cartera con sus nombres de modelo.
-- Entradas  : datos/banca/cartera.parquet.
-- Salidas   : la vista stg_banca_cartera; una fila por mes, ejecutivo, producto, segmento y estado.
SELECT
    IdFecha
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , Estado
    , Saldo
    , NumeroCreditos
    , SaldoProvisiones
FROM {{ source('banca', 'cartera') }}
