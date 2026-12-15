-- Propósito : entrega los alumnos de la cohorte de prueba con su carrera, sus rasgos de grupo como texto y el tema
--             de su llamada (D53).
-- Entradas  : stg_alumno y datos/educacion/modelo/{prediccion,razon,variable}.parquet; la primera dice quién está
--             en la prueba y las otras, de qué familia son las 3 razones de cada alumno.
-- Salidas   : gold/educacion/dim_alumno.parquet; una fila por alumno.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/dim_alumno.parquet',
    options={'compression': 'zstd'}
) }}

-- El tema sale de la familia de las 3 razones del alumno: estudios es «Avance del 1er semestre» y pagos es
-- «Situación económica». Los 4 grupos no se cruzan: suman a todos los alumnos.
WITH TemaPorAlumno AS (
    SELECT
        raz.IdAlumno
        , BOOL_OR(var.Familia = 'Avance del 1er semestre') AS EsEstudios
        , BOOL_OR(var.Familia = 'Situación económica') AS EsPagos
    FROM {{ source('educacion_modelo', 'razon') }} AS raz
    INNER JOIN {{ source('educacion_modelo', 'variable') }} AS var
        ON raz.Variable = var.Variable
    GROUP BY raz.IdAlumno
)

-- Los textos de cada rasgo son los de la columna Grupo de hecho_grupo (D11).
SELECT
    alu.id_alumno AS IdAlumno
    , alu.codigo_carrera AS CodigoCarrera
    , IF(alu.turno_diurno = 1, 'diurno', 'nocturno') AS Turno
    , IF(alu.genero = 0, 'mujer', 'hombre') AS Genero
    , IF(alu.nacionalidad = 1, 'portuguesa', 'otra') AS Nacionalidad
    , IF(alu.internacional = 1, 'sí', 'no') AS Internacional
    , IF(alu.estado_civil = 1, 'soltero', 'otro') AS EstadoCivil
    , CASE
        WHEN alu.edad_ingreso <= 19 THEN '19 o menos'
        WHEN alu.edad_ingreso <= 24 THEN '20 a 24'
        ELSE '25 o más'
    END AS TramoEdad
    , IF(alu.becario = 1, 'sí', 'no') AS Beca
    , CASE
        WHEN tem.EsEstudios AND tem.EsPagos THEN 'ambos'
        WHEN tem.EsEstudios THEN 'estudios'
        WHEN tem.EsPagos THEN 'pagos'
        ELSE 'otro'
    END AS Tema
FROM {{ ref('stg_alumno') }} AS alu
INNER JOIN {{ source('educacion_modelo', 'prediccion') }} AS prd
    ON alu.id_alumno = prd.IdAlumno
INNER JOIN TemaPorAlumno AS tem
    ON alu.id_alumno = tem.IdAlumno
ORDER BY alu.id_alumno
