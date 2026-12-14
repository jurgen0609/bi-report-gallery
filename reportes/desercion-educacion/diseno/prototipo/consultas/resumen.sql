-- Propósito : resume la cohorte de prueba para las cifras de las 2 páginas: alumnos, capacidad, abandono
--             esperado (K4) y abandonos hallados en la capacidad por el modelo y por la regla (D34).
-- Entradas  : las vistas educacion_hecho_prediccion y educacion_hecho_peso de galeria.duckdb.
-- Salidas   : una fila. Los hallados usan el resultado real solo como agregado de la prueba (D12 y D34).
WITH Conteo AS (
    SELECT
        COUNT(*) FILTER (WHERE Modelo = 'completo') AS NumeroVariables
        , COUNT(*) FILTER (WHERE Modelo = 'sensibilidad') AS NumeroVariablesSensibilidad
    FROM educacion_hecho_peso
)

SELECT
    COUNT(*) AS Alumnos
    , SUM(pre.Abandona) AS Abandonos
    , COUNT(*) FILTER (WHERE pre.EnCapacidad) AS Capacidad
    , SUM(pre.Probabilidad) FILTER (WHERE pre.EnCapacidad) AS AbandonoEsperado
    , SUM(pre.Abandona) FILTER (WHERE pre.EnCapacidad) AS HalladosModelo
    , SUM(pre.Abandona) FILTER (WHERE pre.EnCapacidadRegla) AS HalladosRegla
    , ANY_VALUE(pre.MetodoLista) AS MetodoLista
    , ANY_VALUE(cnt.NumeroVariables) AS NumeroVariables
    , ANY_VALUE(cnt.NumeroVariablesSensibilidad) AS NumeroVariablesSensibilidad
FROM educacion_hecho_prediccion AS pre
CROSS JOIN Conteo AS cnt
