-- Propósito : da la etiqueta, la familia y la clase de cada variable del modelo, para las razones frecuentes y
--             los pesos (D38).
-- Entradas  : la vista educacion_hecho_peso de galeria.duckdb y las etiquetas de esta consulta.
-- Salidas   : una fila por variable del modelo completo (26), con su peso. Las etiquetas son las que R4
--             materializa en dim_variable desde el catálogo de ml/desercion; Atendible sigue a D36.
WITH Etiqueta (Variable, Etiqueta, Familia, Atendible) AS (
    VALUES
    ('unidades_aprobadas_s1', 'Unidades aprobadas en el 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('unidades_inscritas_s1', 'Unidades inscritas en el 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('unidades_acreditadas_s1', 'Unidades acreditadas en el 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('unidades_sin_evaluacion_s1', 'Unidades sin evaluación en el 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('evaluaciones_s1', 'Evaluaciones en el 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('nota_s1', 'Nota media del 1er semestre', 'Avance del 1er semestre', TRUE)
    , ('pension_al_dia', 'Pensión al día', 'Situación económica', TRUE)
    , ('deudor', 'Deuda con la institución', 'Situación económica', TRUE)
    , ('becario', 'Beca', 'Situación económica', TRUE)
    , ('desplazado', 'Desplazado de su lugar de origen', 'Condición del alumno', TRUE)
    , ('necesidades_especiales', 'Necesidades educativas especiales', 'Condición del alumno', TRUE)
    , ('codigo_carrera', 'Carrera', 'Ingreso', FALSE)
    , ('turno_diurno', 'Turno', 'Ingreso', FALSE)
    , ('modo_postulacion', 'Modo de ingreso', 'Ingreso', FALSE)
    , ('orden_postulacion', 'Orden de postulación', 'Ingreso', FALSE)
    , ('calificacion_previa', 'Estudios previos', 'Ingreso', FALSE)
    , ('nota_calificacion_previa', 'Nota de estudios previos', 'Ingreso', FALSE)
    , ('nota_admision', 'Nota de admisión', 'Ingreso', FALSE)
    , ('edad_ingreso', 'Edad al ingresar', 'Ingreso', FALSE)
    , ('escolaridad_madre', 'Escolaridad de la madre', 'Familia', FALSE)
    , ('escolaridad_padre', 'Escolaridad del padre', 'Familia', FALSE)
    , ('ocupacion_madre', 'Ocupación de la madre', 'Familia', FALSE)
    , ('ocupacion_padre', 'Ocupación del padre', 'Familia', FALSE)
    , ('tasa_desempleo', 'Desempleo del año de ingreso', 'Economía del año de ingreso', FALSE)
    , ('tasa_inflacion', 'Inflación del año de ingreso', 'Economía del año de ingreso', FALSE)
    , ('variacion_pib', 'PIB del año de ingreso', 'Economía del año de ingreso', FALSE)
)

SELECT
    pes.Variable
    , eti.Etiqueta
    , eti.Familia
    , eti.Atendible
    , pes.Peso
FROM educacion_hecho_peso AS pes
LEFT JOIN Etiqueta AS eti
    ON pes.Variable = eti.Variable
WHERE pes.Modelo = 'completo'
ORDER BY pes.Peso DESC, pes.Variable ASC
