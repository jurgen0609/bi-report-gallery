-- Propósito : entrega las palas y los camiones.
-- Entradas  : el catálogo equipo.
-- Salidas   : la tabla dim_equipo; una fila por equipo.
SELECT
    IdEquipo
    , CodigoEquipo
    , Tipo
    , Material
    , CapacidadNominalT
FROM equipo
