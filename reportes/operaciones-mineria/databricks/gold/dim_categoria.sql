-- Propósito : entrega la jerarquía de tiempos de GMG.
-- Entradas  : el catálogo categoria.
-- Salidas   : la tabla dim_categoria; una fila por categoría.
SELECT
    IdCategoria
    , NombreCategoria
    , IdCategoriaPadre
    , Nivel
    , IdCategoria AS Orden
    , EsProgramado
    , EsDisponible
    , EsOperativo
    , EsTrabajo
FROM categoria
