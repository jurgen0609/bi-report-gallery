-- Propósito : lista las carreras del chip Carrera, agrupadas por turno (D14), con sus alumnos en la cohorte de
--             prueba y en la capacidad.
-- Entradas  : las vistas educacion_dim_carrera, educacion_dim_alumno y educacion_hecho_prediccion de
--             galeria.duckdb.
-- Salidas   : una fila por carrera (17): primero las diurnas y después las nocturnas, por alumnos en la cohorte.
--             La capacidad es global (D9): elegir una carrera filtra la lista, no reparte los 133.
SELECT
    car.CodigoCarrera
    , car.Carrera
    , car.Turno
    , COUNT(pre.IdAlumno) AS Alumnos
    , COUNT(pre.IdAlumno) FILTER (WHERE pre.EnCapacidad) AS EnCapacidad
FROM educacion_dim_carrera AS car
LEFT JOIN educacion_dim_alumno AS alu
    ON car.CodigoCarrera = alu.CodigoCarrera
LEFT JOIN educacion_hecho_prediccion AS pre
    ON alu.IdAlumno = pre.IdAlumno
GROUP BY ALL
ORDER BY car.Turno ASC, Alumnos DESC, car.Carrera ASC
