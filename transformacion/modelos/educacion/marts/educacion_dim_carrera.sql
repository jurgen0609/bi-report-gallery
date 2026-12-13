-- Propósito : entrega las carreras de UCI 697 traducidas al español.
-- Entradas  : stg_alumno, para el turno; los códigos y nombres en inglés son los de la variable Course de UCI.
-- Salidas   : gold/educacion/dim_carrera.parquet; una fila por carrera.
{{ config(
    materialized='external',
    location=var('ruta_gold') ~ '/educacion/dim_carrera.parquet',
    options={'compression': 'zstd'}
) }}

WITH Catalogo (CodigoCarrera, Carrera, CarreraOriginal, DuracionAnios) AS (
    VALUES
    (33, 'Tecnologías de Producción de Biocombustibles', 'Biofuel Production Technologies', 3)
    , (171, 'Diseño de Animación y Multimedia', 'Animation and Multimedia Design', 3)
    , (8014, 'Servicio Social', 'Social Service (evening attendance)', 3)
    , (9003, 'Agronomía', 'Agronomy', 3)
    , (9070, 'Diseño de Comunicación', 'Communication Design', 3)
    , (9085, 'Enfermería Veterinaria', 'Veterinary Nursing', 3)
    , (9119, 'Ingeniería Informática', 'Informatics Engineering', 3)
    , (9130, 'Equinocultura', 'Equinculture', 3)
    , (9147, 'Gestión', 'Management', 3)
    , (9238, 'Servicio Social', 'Social Service', 3)
    , (9254, 'Turismo', 'Tourism', 3)
    , (9500, 'Enfermería', 'Nursing', 4)
    , (9556, 'Higiene Oral', 'Oral Hygiene', 3)
    , (9670, 'Gestión de Publicidad y Marketing', 'Advertising and Marketing Management', 3)
    , (9773, 'Periodismo y Comunicación', 'Journalism and Communication', 3)
    , (9853, 'Educación Básica', 'Basic Education', 3)
    , (9991, 'Gestión', 'Management (evening attendance)', 3)
)

, TurnoPorCarrera AS (
    SELECT
        codigo_carrera
        , IF(MIN(turno_diurno) = 1, 'diurno', 'nocturno') AS Turno
    FROM {{ ref('stg_alumno') }}
    GROUP BY codigo_carrera
)

SELECT
    cat.CodigoCarrera
    , cat.Carrera
    , cat.CarreraOriginal
    , tur.Turno
    , cat.DuracionAnios
FROM Catalogo AS cat
LEFT JOIN TurnoPorCarrera AS tur
    ON cat.CodigoCarrera = tur.codigo_carrera
ORDER BY cat.CodigoCarrera
