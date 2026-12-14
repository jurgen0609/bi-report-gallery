-- Propósito : entrega los alumnos de la cohorte de prueba con su carrera y sus rasgos de grupo como texto.
-- Entradas  : stg_alumno y datos/educacion/modelo/prediccion.parquet, que dice quién está en la prueba.
-- Salidas   : gold/educacion/dim_alumno.parquet; una fila por alumno.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/dim_alumno.parquet',
    options={'compression': 'zstd'}
) }}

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
FROM {{ ref('stg_alumno') }} AS alu
INNER JOIN {{ source('educacion_modelo', 'prediccion') }} AS prd
    ON alu.id_alumno = prd.IdAlumno
ORDER BY alu.id_alumno
