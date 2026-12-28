-- Propósito : expone el hecho patrimonio con sus nombres de modelo.
-- Entradas  : datos/banca/patrimonio.parquet.
-- Salidas   : la vista stg_banca_patrimonio; una fila por mes y escenario.
SELECT
    IdFecha
    , IdEscenario
    , PatrimonioCierre
    , Dividendo
FROM {{ source('banca', 'patrimonio') }}
