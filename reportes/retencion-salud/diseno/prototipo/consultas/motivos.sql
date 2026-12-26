-- Propósito : lista los motivos de salida en su orden, con quien responde por cada uno.
-- Entradas  : motivo, de datos/salud.
-- Salidas   : una fila por motivo; Responsable va vacío en los que no dan acción.
SELECT
    IdMotivo
    , NombreMotivo
    , Responsable
FROM motivo
ORDER BY IdMotivo
