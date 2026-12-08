-- Propósito : expone el hecho plan con sus nombres de modelo.
-- Entradas  : datos/banca/plan.parquet.
-- Salidas   : la vista stg_banca_plan; una fila por mes, escenario, agencia, producto y rubro o meta.
SELECT
    IdFecha
    , IdAgencia
    , IdProducto
    , IdRubro
    , IdEscenario
    , Monto
FROM {{ source('banca', 'plan') }}
