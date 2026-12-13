-- Propósito : calcula en SQL las cifras de control C2, C3, C4, C8 y C9 de educación.
-- Entradas  : stg_alumno.
-- Salidas   : la vista educacion_cifras; una fila por cifra.
WITH Alumno AS (
    SELECT
        *
        -- Con 0 unidades inscritas la razón vale 0: cuenta como menos de la mitad (D8).
        , unidades_inscritas_s1 = 0 OR 2 * unidades_aprobadas_s1 < unidades_inscritas_s1 AS EsBajoMitad
        , pension_al_dia = 0 AS EsPensionAtrasada
    FROM {{ ref('stg_alumno') }}
)

-- Cada alumno aporta un código por conteo que lo incluye.
, Codigos AS (
    SELECT
        UNNEST([
            'c02_filas'
            , 'c03_' || LOWER(situacion_final)
            , IF(situacion_final = 'Dropout', 'c03_abandona', 'c03_no_abandona')
            , 'c04_carrera_' || CAST(codigo_carrera AS VARCHAR)
            , IF(EsBajoMitad OR EsPensionAtrasada, 'c08_marcados', NULL)
            , IF(EsBajoMitad, 'c08_bajo_mitad', NULL)
            , IF(unidades_inscritas_s1 = 0, 'c08_sin_unidades', NULL)
            , IF(EsPensionAtrasada, 'c08_pension_atrasada', NULL)
            , IF(EsBajoMitad AND EsPensionAtrasada, 'c08_ambas', NULL)
            , CASE
                WHEN edad_ingreso <= 19 THEN 'c09_edad_19_o_menos'
                WHEN edad_ingreso <= 24 THEN 'c09_edad_20_a_24'
                ELSE 'c09_edad_25_o_mas'
            END
            , IF(genero = 0, 'c09_genero_mujer', 'c09_genero_hombre')
            , IF(nacionalidad = 1, 'c09_nacionalidad_portuguesa', 'c09_nacionalidad_otra')
            , IF(internacional = 1, 'c09_internacional_si', 'c09_internacional_no')
            , IF(estado_civil = 1, 'c09_estado_civil_soltero', 'c09_estado_civil_otro')
            , IF(becario = 1, 'c09_beca_si', 'c09_beca_no')
        ]) AS Codigo
    FROM Alumno
)

, TurnosPorCarrera AS (
    SELECT
        codigo_carrera
        , COUNT(DISTINCT turno_diurno) AS CantidadTurnos
    FROM Alumno
    GROUP BY codigo_carrera
)

SELECT
    Codigo
    , CAST(COUNT(*) AS DECIMAL(38, 6)) AS Valor
FROM Codigos
WHERE Codigo IS NOT NULL
GROUP BY Codigo
UNION ALL
-- El id sintético no es una columna de UCI.
SELECT
    'c02_columnas' AS Codigo
    , CAST(COUNT(*) AS DECIMAL(38, 6)) AS Valor
FROM information_schema.columns
WHERE
    table_name = 'stg_alumno'
    AND column_name != 'id_alumno'
UNION ALL
SELECT
    'c04_carreras' AS Codigo
    , CAST(COUNT(*) AS DECIMAL(38, 6)) AS Valor
FROM TurnosPorCarrera
UNION ALL
SELECT
    'c04_carreras_con_dos_turnos' AS Codigo
    , CAST(COUNT(*) FILTER (WHERE CantidadTurnos > 1) AS DECIMAL(38, 6)) AS Valor
FROM TurnosPorCarrera
UNION ALL
SELECT
    'c09_internacional_distinto_de_nacionalidad' AS Codigo
    , CAST(COUNT(*) FILTER (WHERE internacional != IF(nacionalidad = 1, 0, 1)) AS DECIMAL(38, 6)) AS Valor
FROM Alumno
