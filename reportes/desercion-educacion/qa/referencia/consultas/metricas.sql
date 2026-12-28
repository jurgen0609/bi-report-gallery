-- Propósito : da las métricas de cada método en la media de validación y en la prueba, para la ventaja sobre la
--             regla (K7), la sensibilidad y la tabla de la página 2.
-- Entradas  : la vista educacion_hecho_metrica de galeria.duckdb.
-- Salidas   : una fila por modelo, métrica y muestra, sin los pliegues (34).
SELECT
    Modelo
    , Metrica
    , Muestra
    , Valor
FROM educacion_hecho_metrica
WHERE Muestra IN ('media de validación', 'prueba')
ORDER BY Modelo, Metrica, Muestra
