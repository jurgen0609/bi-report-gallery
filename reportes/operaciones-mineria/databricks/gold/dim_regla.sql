-- Propósito : entrega las reglas de la lista de acción.
-- Entradas  : el catálogo regla.
-- Salidas   : la tabla dim_regla; una fila por regla.
SELECT
    IdRegla
    , CodigoRegla
    , Prioridad
    , Forma
    , Condicion
    , Accion
    , UmbralMinutos
    , UmbralCamiones
    , UmbralPorcentaje
FROM regla
