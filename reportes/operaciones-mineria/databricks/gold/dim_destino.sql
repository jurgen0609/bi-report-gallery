-- Propósito : entrega los destinos con el acarreo estándar de su rampa.
-- Entradas  : el catálogo destino.
-- Salidas   : la tabla dim_destino; una fila por destino.
SELECT
    IdDestino
    , NombreDestino
    , Rampa
    , AcarreoEstandarMinutos
FROM destino
