-- Propósito : expone los alumnos de UCI 697 con nombres en español y un id sintético.
-- Entradas  : datos/educacion/alumno.parquet.
-- Salidas   : la vista stg_alumno; una fila por alumno. El id sale de su fila en el archivo (A0001 a A4424).
SELECT
    'A' || LPAD(CAST(Fila AS VARCHAR), 4, '0') AS id_alumno
    , "Marital status" AS estado_civil
    , "Application mode" AS modo_postulacion
    , "Application order" AS orden_postulacion
    , Course AS codigo_carrera
    -- El encabezado de UCI termina en un tabulador.
    , {{ '"Daytime/evening attendance\t"' }} AS turno_diurno
    , "Previous qualification" AS calificacion_previa
    , "Previous qualification (grade)" AS nota_calificacion_previa
    , Nacionality AS nacionalidad
    , "Mother's qualification" AS escolaridad_madre
    , "Father's qualification" AS escolaridad_padre
    , "Mother's occupation" AS ocupacion_madre
    , "Father's occupation" AS ocupacion_padre
    , "Admission grade" AS nota_admision
    , Displaced AS desplazado
    , "Educational special needs" AS necesidades_especiales
    , Debtor AS deudor
    , "Tuition fees up to date" AS pension_al_dia
    , Gender AS genero
    , "Scholarship holder" AS becario
    , "Age at enrollment" AS edad_ingreso
    , International AS internacional
    , "Curricular units 1st sem (credited)" AS unidades_acreditadas_s1
    , "Curricular units 1st sem (enrolled)" AS unidades_inscritas_s1
    , "Curricular units 1st sem (evaluations)" AS evaluaciones_s1
    , "Curricular units 1st sem (approved)" AS unidades_aprobadas_s1
    , "Curricular units 1st sem (grade)" AS nota_s1
    , "Curricular units 1st sem (without evaluations)" AS unidades_sin_evaluacion_s1
    , "Curricular units 2nd sem (credited)" AS unidades_acreditadas_s2
    , "Curricular units 2nd sem (enrolled)" AS unidades_inscritas_s2
    , "Curricular units 2nd sem (evaluations)" AS evaluaciones_s2
    , "Curricular units 2nd sem (approved)" AS unidades_aprobadas_s2
    , "Curricular units 2nd sem (grade)" AS nota_s2
    , "Curricular units 2nd sem (without evaluations)" AS unidades_sin_evaluacion_s2
    , "Unemployment rate" AS tasa_desempleo
    , "Inflation rate" AS tasa_inflacion
    , GDP AS variacion_pib
    , Target AS situacion_final
FROM {{ source('educacion', 'alumno') }}
