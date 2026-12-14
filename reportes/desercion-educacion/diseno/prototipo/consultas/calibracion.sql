-- Propósito : da la calibración por decil de la página 2: probabilidad media dicha contra tasa real de
--             abandono (K6).
-- Entradas  : la vista educacion_hecho_calibracion de galeria.duckdb.
-- Salidas   : una fila por decil (10), con 89 alumnos en los deciles 1 a 5 y 88 en los 6 a 10 (D29).
SELECT
    Decil
    , Alumnos
    , ProbabilidadMedia
    , TasaReal
FROM educacion_hecho_calibracion
ORDER BY Decil
