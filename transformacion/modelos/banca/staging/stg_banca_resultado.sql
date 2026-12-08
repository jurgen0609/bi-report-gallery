-- Propósito : expone el hecho resultado con sus nombres de modelo.
-- Entradas  : datos/banca/resultado.parquet.
-- Salidas   : la vista stg_banca_resultado; una fila por mes, agencia, producto y rubro.
SELECT
    IdFecha
    , IdAgencia
    , IdProducto
    , IdRubro
    , Monto
FROM {{ source('banca', 'resultado') }}
