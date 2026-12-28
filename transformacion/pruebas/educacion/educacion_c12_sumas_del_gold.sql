-- Propósito : las sumas del gold de educación cuadran con la cifra de control C12 y con D33.
-- Entradas  : los hechos de predicción, captura, calibración, grupo y métrica.
-- Salidas   : una fila por control que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Control, Valor) AS (
    VALUES
    ('calibracion_alumnos', 885)
    , ('calibracion_decil_1', 89)
    , ('calibracion_decil_2', 89)
    , ('calibracion_decil_3', 89)
    , ('calibracion_decil_4', 89)
    , ('calibracion_decil_5', 89)
    , ('calibracion_decil_6', 88)
    , ('calibracion_decil_7', 88)
    , ('calibracion_decil_8', 88)
    , ('calibracion_decil_9', 88)
    , ('calibracion_decil_10', 88)
    , ('grupo_alumnos_Beca', 885)
    , ('grupo_alumnos_Edad al ingresar', 885)
    , ('grupo_alumnos_Estado civil', 885)
    , ('grupo_alumnos_Género', 885)
    , ('grupo_alumnos_Internacional', 885)
    , ('grupo_alumnos_Nacionalidad', 885)
    , ('grupo_capacidad_Beca', 133)
    , ('grupo_capacidad_Edad al ingresar', 133)
    , ('grupo_capacidad_Estado civil', 133)
    , ('grupo_capacidad_Género', 133)
    , ('grupo_capacidad_Internacional', 133)
    , ('grupo_capacidad_Nacionalidad', 133)
    , ('captura_100_hallados_modelo', 284)
    , ('captura_100_hallados_regla', 284)
    , ('captura_100_hallados_azar', 284)
    , ('captura_100_recall_modelo', 1)
    , ('captura_100_recall_regla', 1)
    , ('captura_100_recall_azar', 1)
    , ('captura_15_contactados_modelo', 133)
    , ('captura_15_contactados_regla', 133)
    , ('captura_15_contactados_azar', 133)
    -- Diferencia entre el recall de la captura y el K2 de prueba del mismo método.
    , ('captura_15_recall_menos_k2_modelo', 0)
    , ('captura_15_recall_menos_k2_regla', 0)
    , ('captura_15_recall_menos_k2_azar', 0)
    , ('prediccion_en_capacidad', 133)
    , ('prediccion_en_capacidad_regla', 133)
)

-- El método «modelo» de la captura es el elegido, la logística (D16).
, Metodo (Metodo, Modelo) AS (
    VALUES
    ('modelo', 'logística')
    , ('regla', 'regla')
    , ('azar', 'azar')
)

, Medida AS (
    SELECT
        'calibracion_alumnos' AS Control
        , SUM(Alumnos) AS Valor
    FROM {{ ref('educacion_hecho_calibracion') }}
    UNION ALL
    SELECT
        'calibracion_decil_' || CAST(Decil AS VARCHAR) AS Control
        , Alumnos AS Valor
    FROM {{ ref('educacion_hecho_calibracion') }}
    UNION ALL
    SELECT
        'grupo_alumnos_' || Rasgo AS Control
        , SUM(Alumnos) AS Valor
    FROM {{ ref('educacion_hecho_grupo') }}
    GROUP BY Rasgo
    UNION ALL
    SELECT
        'grupo_capacidad_' || Rasgo AS Control
        , SUM(EnCapacidad) AS Valor
    FROM {{ ref('educacion_hecho_grupo') }}
    GROUP BY Rasgo
    UNION ALL
    SELECT
        'captura_100_hallados_' || Metodo AS Control
        , Hallados AS Valor
    FROM {{ ref('educacion_hecho_captura') }}
    WHERE Percentil = 100
    UNION ALL
    SELECT
        'captura_100_recall_' || Metodo AS Control
        , Recall AS Valor
    FROM {{ ref('educacion_hecho_captura') }}
    WHERE Percentil = 100
    UNION ALL
    SELECT
        'captura_15_contactados_' || Metodo AS Control
        , Contactados AS Valor
    FROM {{ ref('educacion_hecho_captura') }}
    WHERE Percentil = 15
    UNION ALL
    SELECT
        'captura_15_recall_menos_k2_' || cap.Metodo AS Control
        , cap.Recall - met.Valor AS Valor
    FROM {{ ref('educacion_hecho_captura') }} AS cap
    INNER JOIN Metodo AS mtd
        ON cap.Metodo = mtd.Metodo
    INNER JOIN {{ ref('educacion_hecho_metrica') }} AS met
        ON
            mtd.Modelo = met.Modelo
            AND met.Metrica = 'K2'
            AND met.Muestra = 'prueba'
    WHERE cap.Percentil = 15
    UNION ALL
    SELECT
        'prediccion_en_capacidad' AS Control
        , COUNT(*) FILTER (WHERE EnCapacidad) AS Valor
    FROM {{ ref('educacion_hecho_prediccion') }}
    UNION ALL
    SELECT
        'prediccion_en_capacidad_regla' AS Control
        , COUNT(*) FILTER (WHERE EnCapacidadRegla) AS Valor
    FROM {{ ref('educacion_hecho_prediccion') }}
)

SELECT
    esp.Control
    , esp.Valor AS ValorEsperado
    , med.Valor AS ValorGold
FROM Esperada AS esp
LEFT JOIN Medida AS med
    ON esp.Control = med.Control
WHERE esp.Valor IS DISTINCT FROM med.Valor
