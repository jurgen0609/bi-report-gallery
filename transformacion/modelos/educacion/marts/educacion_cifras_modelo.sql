-- Propósito : calcula en SQL, desde el gold, las cifras de control del modelo (C5, C6, C7, C13, C15 y C16).
-- Entradas  : stg_alumno y los marts de educación.
-- Salidas   : la vista educacion_cifras_modelo; una fila por cifra, con los códigos de ml/desercion/manifiesto.json.
WITH Cohorte AS (
    SELECT
        COUNT(*) AS Alumnos
        , SUM(Abandona) AS Abandonos
        -- El 15 % de la cohorte, hacia arriba y en enteros (D9 y D30).
        , (15 * COUNT(*) + 99) // 100 AS Capacidad
    FROM {{ ref('educacion_hecho_prediccion') }}
)

, Total AS (
    SELECT
        COUNT(*) AS Alumnos
        , COUNT(*) FILTER (WHERE situacion_final = 'Dropout') AS Abandonos
    FROM {{ ref('stg_alumno') }}
)

SELECT
    'c05_prueba' AS Codigo
    , CAST(Alumnos AS DECIMAL(38, 6)) AS Valor
FROM Cohorte
UNION ALL
SELECT
    'c05_prueba_abandonos' AS Codigo
    , CAST(Abandonos AS DECIMAL(38, 6)) AS Valor
FROM Cohorte
UNION ALL
SELECT
    'c05_entrenamiento' AS Codigo
    , CAST(tot.Alumnos - coh.Alumnos AS DECIMAL(38, 6)) AS Valor
FROM Total AS tot
CROSS JOIN Cohorte AS coh
UNION ALL
SELECT
    'c05_entrenamiento_abandonos' AS Codigo
    , CAST(tot.Abandonos - coh.Abandonos AS DECIMAL(38, 6)) AS Valor
FROM Total AS tot
CROSS JOIN Cohorte AS coh
UNION ALL
SELECT
    'c06_capacidad' AS Codigo
    , CAST(Capacidad AS DECIMAL(38, 6)) AS Valor
FROM Cohorte
UNION ALL
SELECT
    IF(Modelo = 'completo', 'c07_variables', 'c07_variables_sensibilidad') AS Codigo
    , CAST(COUNT(*) AS DECIMAL(38, 6)) AS Valor
FROM {{ ref('educacion_hecho_peso') }}
GROUP BY Modelo
UNION ALL
-- K4 solo existe si la lista es la del modelo (D28).
SELECT
    'c13_abandono_esperado' AS Codigo
    , CAST(SUM(Probabilidad) AS DECIMAL(38, 6)) AS Valor
FROM {{ ref('educacion_hecho_prediccion') }}
WHERE
    EnCapacidad
    AND MetodoLista = 'modelo'
UNION ALL
SELECT
    'c15_' || TRANSLATE(LOWER(Modelo || '_' || Metrica || '_' || Muestra), 'áéíóú ', 'aeiou_') AS Codigo
    , CAST(Valor AS DECIMAL(38, 6)) AS Valor
FROM {{ ref('educacion_hecho_metrica') }}
UNION ALL
SELECT
    'c16_recall_azar' AS Codigo
    , CAST(ROUND(Capacidad / Alumnos, 4) AS DECIMAL(38, 6)) AS Valor
FROM Cohorte
