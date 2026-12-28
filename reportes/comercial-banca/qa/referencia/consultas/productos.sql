-- Propósito : lista los productos que coloca el banco, con el estándar de respuesta de cada uno (K6).
-- Entradas  : las vistas banca_dim_producto y stg_banca_parametro_solicitud de galeria.duckdb.
-- Salidas   : una fila por producto con solicitudes, en el orden de la dimensión. El estándar está en días
--             hábiles, del ingreso a la decisión (spec, sección 8).
SELECT
    prd.IdProducto
    , prd.NombreProducto AS Producto
    , par.EstandarDias
FROM banca_dim_producto AS prd
INNER JOIN stg_banca_parametro_solicitud AS par
    ON prd.IdProducto = par.IdProducto
ORDER BY prd.IdProducto
