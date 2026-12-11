-- Propósito : lista las semanas ISO que el prototipo ofrece en el chip Semana, con sus marcas de estado.
-- Entradas  : la vista banca_dim_fecha de galeria.duckdb.
-- Salidas   : una fila por semana: S28 a S40 y S01 de 2026, y la S39 de 2025. El mes a la fecha es el
--             del último día hábil de la semana hasta el corte del 30/09/2026, y llega hasta ese día.
WITH Semana AS (
    SELECT
        ISOYEAR(Fecha) AS AnioIso
        , WEEKOFYEAR(Fecha) AS SemanaIso
        , MIN(Fecha) AS Inicio
        , MAX(Fecha) AS Fin
        , COUNT(*) FILTER (WHERE EsDiaHabil) AS Habiles
        , MAX(Fecha) FILTER (WHERE EsDiaHabil AND Fecha <= DATE '2026-09-30') AS UltimoHabil
    FROM banca_dim_fecha
    GROUP BY ALL
)

SELECT
    AnioIso
    , SemanaIso
    , Habiles
    , AnioIso || '-S' || LPAD(CAST(SemanaIso AS VARCHAR), 2, '0') AS Clave
    , STRFTIME(Inicio, '%Y-%m-%d') AS Inicio
    , STRFTIME(Fin, '%Y-%m-%d') AS Fin
    , 'S' || LPAD(CAST(SemanaIso AS VARCHAR), 2, '0') || ', '
    || IF(MONTH(Inicio) = MONTH(Fin), STRFTIME(Inicio, '%d'), STRFTIME(Inicio, '%d/%m'))
    || ' al ' || STRFTIME(Fin, '%d/%m') AS Etiqueta
    , Fin > DATE '2026-09-30' AS EnCurso
    , AnioIso = 2026 AS ConMeta
    , AnioIso = 2026 AND SemanaIso > 1 AS ConPy
    , STRFTIME(UltimoHabil, '%Y-%m-01') AS InicioMes
    , STRFTIME(UltimoHabil, '%Y-%m-%d') AS FinMes
FROM Semana
WHERE
    (AnioIso = 2026 AND (SemanaIso = 1 OR SemanaIso BETWEEN 28 AND 40))
    OR (AnioIso = 2025 AND SemanaIso = 39)
ORDER BY AnioIso, SemanaIso
