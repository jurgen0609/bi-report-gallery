-- Propósito : exige la cifra C7 firmada de Comercial: trece semanas, de la S28 a la S40, con el avance
--             más bajo en la S33 (81.8), el más alto en la S38 (107.1) y la S40 al corte en 95.3.
-- Entradas  : banca_cifras_comercial.
-- Salidas   : una fila si la tendencia no tiene trece semanas o no coincide; sin filas, la prueba pasa.
WITH Tendencia AS (
    SELECT
        Codigo
        , Valor
    FROM {{ ref('banca_cifras_comercial') }}
    WHERE Codigo LIKE 'c07_avance_s%_pct'
)

SELECT
    COUNT(*) AS Semanas
    , MIN(Valor) AS Minimo
    , MAX(Valor) AS Maximo
    , MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s33_pct') AS SemanaMinima
    , MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s38_pct') AS SemanaMaxima
    , MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s40_pct') AS EnCurso
FROM Tendencia
HAVING
    COUNT(*) <> 13
    OR MIN(Valor) IS DISTINCT FROM 81.8
    OR MAX(Valor) IS DISTINCT FROM 107.1
    OR MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s33_pct') IS DISTINCT FROM 81.8
    OR MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s38_pct') IS DISTINCT FROM 107.1
    OR MAX(Valor) FILTER (WHERE Codigo = 'c07_avance_s40_pct') IS DISTINCT FROM 95.3
