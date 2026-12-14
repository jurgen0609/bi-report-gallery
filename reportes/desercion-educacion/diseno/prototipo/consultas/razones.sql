-- Propósito : cuenta, por carrera y variable, los alumnos de la capacidad que tienen esa variable entre sus 3
--             razones, para las razones frecuentes y el titular de la página 1.
-- Entradas  : las vistas educacion_hecho_razon, educacion_hecho_prediccion y educacion_dim_alumno de
--             galeria.duckdb.
-- Salidas   : una fila por carrera y variable con al menos un alumno en la capacidad. Cada alumno es de una sola
--             carrera y nombra cada variable una sola vez, así que la suma entre carreras da el total.
SELECT
    alu.CodigoCarrera
    , rzn.Variable
    , BOOL_OR(rzn.Atendible) AS Atendible
    , COUNT(*) AS Alumnos
FROM educacion_hecho_razon AS rzn
INNER JOIN educacion_hecho_prediccion AS pre
    ON rzn.IdAlumno = pre.IdAlumno
INNER JOIN educacion_dim_alumno AS alu
    ON rzn.IdAlumno = alu.IdAlumno
WHERE pre.EnCapacidad
GROUP BY ALL
ORDER BY alu.CodigoCarrera ASC, Alumnos DESC, rzn.Variable ASC
