-- Propósito : da el desempeño por grupo de la página 2 (K8): recall en la capacidad, abandonos hallados sobre
--             los del grupo y tasa de abandono del grupo.
-- Entradas  : las vistas educacion_hecho_grupo, educacion_hecho_prediccion y educacion_dim_alumno de
--             galeria.duckdb.
-- Salidas   : una fila por rasgo y grupo de los 5 rasgos que se muestran (11). «Internacional» no va: es
--             idéntico a nacionalidad en cada alumno (R1).
WITH Alumno AS (
    SELECT
        pre.Abandona
        , pre.EnCapacidad
        , alu.Genero
        , alu.Nacionalidad
        , alu.EstadoCivil
        , alu.TramoEdad
        , alu.Beca
    FROM educacion_hecho_prediccion AS pre
    INNER JOIN educacion_dim_alumno AS alu
        ON pre.IdAlumno = alu.IdAlumno
)

, Grupo AS (
    SELECT
        'Género' AS Rasgo
        , Genero AS Grupo
        , Abandona
        , EnCapacidad
    FROM Alumno
    UNION ALL
    SELECT
        'Nacionalidad' AS Rasgo
        , Nacionalidad AS Grupo
        , Abandona
        , EnCapacidad
    FROM Alumno
    UNION ALL
    SELECT
        'Estado civil' AS Rasgo
        , EstadoCivil AS Grupo
        , Abandona
        , EnCapacidad
    FROM Alumno
    UNION ALL
    SELECT
        'Edad al ingresar' AS Rasgo
        , TramoEdad AS Grupo
        , Abandona
        , EnCapacidad
    FROM Alumno
    UNION ALL
    SELECT
        'Beca' AS Rasgo
        , Beca AS Grupo
        , Abandona
        , EnCapacidad
    FROM Alumno
)

, Hallados AS (
    SELECT
        Rasgo
        , Grupo
        , SUM(Abandona) FILTER (WHERE EnCapacidad) AS Hallados
    FROM Grupo
    GROUP BY ALL
)

SELECT
    gru.Rasgo
    , gru.Grupo
    , gru.Alumnos
    , gru.Abandonos
    , hal.Hallados
    , gru.EnCapacidad
    , gru.Recall
    , gru.Brier
    , gru.GrupoChico
    , ROUND(gru.Abandonos / gru.Alumnos, 4) AS TasaAbandono
FROM educacion_hecho_grupo AS gru
INNER JOIN Hallados AS hal
    ON gru.Rasgo = hal.Rasgo AND gru.Grupo = hal.Grupo
ORDER BY
    CASE gru.Rasgo
        WHEN 'Edad al ingresar' THEN 1
        WHEN 'Beca' THEN 2
        WHEN 'Género' THEN 3
        WHEN 'Estado civil' THEN 4
        ELSE 5
    END
    , gru.Grupo
