-- Propósito : da el peso de cada variable en el modelo completo y en el de sensibilidad (D35), para la página 2.
-- Entradas  : la vista educacion_hecho_peso de galeria.duckdb.
-- Salidas   : una fila por modelo y variable (26 y 23), de mayor a menor peso.
SELECT
    Modelo
    , Variable
    , Peso
FROM educacion_hecho_peso
ORDER BY Modelo ASC, Peso DESC, Variable ASC
