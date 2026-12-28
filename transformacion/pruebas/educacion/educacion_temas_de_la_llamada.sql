-- Propósito : los alumnos a llamar se reparten en los temas de la llamada como fija la spec (D53): 76 de estudios y
--             pagos, 52 solo de estudios, 5 solo de pagos y ninguno sin tema; y el reparto de los 885 suma a todos.
-- Entradas  : educacion_dim_alumno, educacion_hecho_prediccion y educacion_dim_tema.
-- Salidas   : una fila por tema que no da lo esperado; sin filas, la prueba pasa.
WITH Esperado (Tema, ALlamar) AS (
    VALUES
    ('ambos', 76)
    , ('estudios', 52)
    , ('pagos', 5)
    , ('otro', 0)
)

, Medido AS (
    SELECT
        tem.Tema
        , COUNT(alu.IdAlumno) FILTER (WHERE prd.EnCapacidad) AS ALlamar
        , COUNT(alu.IdAlumno) AS Alumnos
    FROM {{ ref('educacion_dim_tema') }} AS tem
    LEFT JOIN {{ ref('educacion_dim_alumno') }} AS alu
        ON tem.Tema = alu.Tema
    LEFT JOIN {{ ref('educacion_hecho_prediccion') }} AS prd
        ON alu.IdAlumno = prd.IdAlumno
    GROUP BY tem.Tema
)

SELECT
    esp.Tema AS Control
    , esp.ALlamar AS Esperado
    , med.ALlamar AS Obtenido
FROM Esperado AS esp
LEFT JOIN Medido AS med
    ON esp.Tema = med.Tema
WHERE esp.ALlamar IS DISTINCT FROM med.ALlamar
UNION ALL
SELECT
    'alumnos con tema' AS Control
    , 885 AS Esperado
    , SUM(Alumnos) AS Obtenido
FROM Medido
HAVING SUM(Alumnos) <> 885
