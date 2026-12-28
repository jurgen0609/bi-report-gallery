-- Propósito : entrega las causas de tiempo.
-- Entradas  : el catálogo causa.
-- Salidas   : la tabla dim_causa; una fila por causa.
SELECT
    IdCausa
    , NombreCausa
    , IdCategoria
FROM causa
