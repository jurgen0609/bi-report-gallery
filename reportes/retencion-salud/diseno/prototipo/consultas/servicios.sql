-- Propósito : lista los servicios del hospital en su orden.
-- Entradas  : servicio, de datos/salud.
-- Salidas   : una fila por servicio.
SELECT
    IdServicio
    , NombreServicio
FROM servicio
ORDER BY IdServicio
