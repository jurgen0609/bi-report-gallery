-- Propósito : expone las ventas de la muestra con sus nombres de modelo.
-- Entradas  : datos/muestra/venta.parquet.
-- Salidas   : la vista stg_muestra_venta; una fila por venta.
SELECT
    IdVenta
    , IdFecha
    , IdTienda
    , MontoVenta
FROM {{ source('muestra', 'venta') }}
