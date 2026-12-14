-- Propósito : da la curva de captura de la página 2: abandonos hallados por porcentaje de alumnos contactados,
--             para el modelo, la regla y el azar (K2).
-- Entradas  : la vista educacion_hecho_captura de galeria.duckdb.
-- Salidas   : una fila por percentil (1 a 100) y método (300). El percentil 15 es la capacidad.
SELECT
    Metodo
    , Percentil
    , Contactados
    , Hallados
    , Recall
FROM educacion_hecho_captura
ORDER BY Metodo, Percentil
