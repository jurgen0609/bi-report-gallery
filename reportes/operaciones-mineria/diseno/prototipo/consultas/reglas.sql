-- Propósito : trae las reglas de la lista de acción con su umbral en palabras, para el overlay «¿Cómo leer?».
-- Entradas  : la vista mineria_dim_regla de galeria.duckdb.
-- Salidas   : una fila por regla (A1 a A4), en orden de prioridad.
SELECT
    CodigoRegla
    , Prioridad
    , Forma
    , Condicion
    , Accion
FROM mineria_dim_regla
ORDER BY Prioridad, CodigoRegla
