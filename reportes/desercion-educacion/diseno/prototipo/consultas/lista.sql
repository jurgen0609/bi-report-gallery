-- Propósito : arma la lista de acción de la página 1: cada alumno de la cohorte de prueba en su puesto de riesgo,
--             con sus 3 razones.
-- Entradas  : las vistas educacion_hecho_prediccion, educacion_hecho_razon, educacion_dim_alumno y
--             educacion_dim_carrera de galeria.duckdb.
-- Salidas   : una fila por alumno (885), en el orden del puesto. Sin el resultado real: al corte el tutor no
--             sabe quién abandonará (D12).
WITH Razon AS (
    SELECT
        IdAlumno
        , MAX(Texto) FILTER (WHERE Orden = 1) AS Razon1
        , BOOL_OR(Atendible) FILTER (WHERE Orden = 1) AS Atendible1
        , MAX(Texto) FILTER (WHERE Orden = 2) AS Razon2
        , BOOL_OR(Atendible) FILTER (WHERE Orden = 2) AS Atendible2
        , MAX(Texto) FILTER (WHERE Orden = 3) AS Razon3
        , BOOL_OR(Atendible) FILTER (WHERE Orden = 3) AS Atendible3
    FROM educacion_hecho_razon
    GROUP BY ALL
)

SELECT
    pre.Puesto
    , pre.IdAlumno
    , alu.CodigoCarrera
    , car.Carrera
    , alu.Turno
    , pre.Probabilidad
    , pre.EnCapacidad
    , rzn.Razon1
    , rzn.Atendible1
    , rzn.Razon2
    , rzn.Atendible2
    , rzn.Razon3
    , rzn.Atendible3
FROM educacion_hecho_prediccion AS pre
INNER JOIN educacion_dim_alumno AS alu
    ON pre.IdAlumno = alu.IdAlumno
INNER JOIN educacion_dim_carrera AS car
    ON alu.CodigoCarrera = car.CodigoCarrera
LEFT JOIN Razon AS rzn
    ON pre.IdAlumno = rzn.IdAlumno
ORDER BY pre.Puesto
