-- Propósito : expone el hecho desembolso con sus nombres de modelo.
-- Entradas  : datos/banca/desembolso.parquet.
-- Salidas   : la vista stg_banca_desembolso; una fila por operación desembolsada.
SELECT
    IdDesembolso
    , CodigoOperacion
    , IdFecha
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , Monto
    , TasaEfectivaAnual
    , PlazoMeses
FROM {{ source('banca', 'desembolso') }}
