-- Propósito : cada hecho tiene una fila por su grano, con las filas de la sección 9, y la dimensión de alumnos
--             reparte a los alumnos como hecho_grupo. La de variables tiene 11 atendibles.
-- Entradas  : los marts de educación.
-- Salidas   : una fila por clave repetida, conteo distinto o grupo que no coincide; sin filas, la prueba pasa.
WITH Esperada (Tabla, Filas) AS (
    VALUES
    ('dim_alumno', 885)
    , ('dim_carrera', 17)
    , ('dim_variable', 26)
    , ('dim_tema', 4)
    , ('hecho_prediccion', 885)
    -- 885 alumnos con 3 razones cada uno.
    , ('hecho_razon', 2655)
    , ('hecho_captura', 300)
    , ('hecho_calibracion', 10)
    , ('hecho_grupo', 13)
    , ('hecho_metrica', 129)
    , ('hecho_peso', 49)
)

-- Filas y claves distintas de cada tabla: si difieren, la clave se repite.
, Medida AS (
    SELECT
        'dim_alumno' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT IdAlumno) AS Claves
    FROM {{ ref('educacion_dim_alumno') }}
    UNION ALL
    SELECT
        'dim_carrera' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CodigoCarrera) AS Claves
    FROM {{ ref('educacion_dim_carrera') }}
    UNION ALL
    SELECT
        'dim_variable' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT Variable) AS Claves
    FROM {{ ref('educacion_dim_variable') }}
    UNION ALL
    SELECT
        'dim_tema' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT Tema) AS Claves
    FROM {{ ref('educacion_dim_tema') }}
    UNION ALL
    SELECT
        'hecho_prediccion' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT IdAlumno) AS Claves
    FROM {{ ref('educacion_hecho_prediccion') }}
    UNION ALL
    SELECT
        'hecho_razon' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CONCAT_WS('|', IdAlumno, Orden)) AS Claves
    FROM {{ ref('educacion_hecho_razon') }}
    UNION ALL
    SELECT
        'hecho_captura' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CONCAT_WS('|', Percentil, Metodo)) AS Claves
    FROM {{ ref('educacion_hecho_captura') }}
    UNION ALL
    SELECT
        'hecho_calibracion' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT Decil) AS Claves
    FROM {{ ref('educacion_hecho_calibracion') }}
    UNION ALL
    SELECT
        'hecho_grupo' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CONCAT_WS('|', Rasgo, Grupo)) AS Claves
    FROM {{ ref('educacion_hecho_grupo') }}
    UNION ALL
    SELECT
        'hecho_metrica' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CONCAT_WS('|', Modelo, Metrica, Muestra)) AS Claves
    FROM {{ ref('educacion_hecho_metrica') }}
    UNION ALL
    SELECT
        'hecho_peso' AS Tabla
        , COUNT(*) AS Filas
        , COUNT(DISTINCT CONCAT_WS('|', Modelo, Variable)) AS Claves
    FROM {{ ref('educacion_hecho_peso') }}
)

, Rasgo AS (
    SELECT
        UNNEST(['Género', 'Nacionalidad', 'Internacional', 'Estado civil', 'Edad al ingresar', 'Beca']) AS Rasgo
        , UNNEST([Genero, Nacionalidad, Internacional, EstadoCivil, TramoEdad, Beca]) AS Grupo
    FROM {{ ref('educacion_dim_alumno') }}
)

, GrupoDeDimension AS (
    SELECT
        Rasgo
        , Grupo
        , COUNT(*) AS Alumnos
    FROM Rasgo
    GROUP BY Rasgo, Grupo
)

SELECT
    esp.Tabla AS Control
    , esp.Filas AS Esperado
    , med.Filas AS Obtenido
FROM Esperada AS esp
LEFT JOIN Medida AS med
    ON esp.Tabla = med.Tabla
WHERE
    esp.Filas IS DISTINCT FROM med.Filas
    OR med.Filas IS DISTINCT FROM med.Claves
UNION ALL
SELECT
    COALESCE(hec.Rasgo, dim.Rasgo) || ': ' || COALESCE(hec.Grupo, dim.Grupo) AS Control
    , hec.Alumnos AS Esperado
    , dim.Alumnos AS Obtenido
FROM {{ ref('educacion_hecho_grupo') }} AS hec
FULL OUTER JOIN GrupoDeDimension AS dim
    ON
        hec.Rasgo = dim.Rasgo
        AND hec.Grupo = dim.Grupo
WHERE hec.Alumnos IS DISTINCT FROM dim.Alumnos
UNION ALL
-- D36: las variables que el tutor puede atender.
SELECT
    'dim_variable: atendibles' AS Control
    , 11 AS Esperado
    , COUNT(*) AS Obtenido
FROM {{ ref('educacion_dim_variable') }}
WHERE Atendible
HAVING COUNT(*) <> 11
