-- Propósito : lista las semanas ISO del prototipo, con su mes y la marca de la semana que eligen Año y Mes.
-- Entradas  : la vista banca_dim_fecha de galeria.duckdb.
-- Salidas   : una fila por semana: S20 a S40 de 2026 y S28 a S39 de 2025. El mes de una semana es el de su
--             último día hábil hasta el corte del 30/09/2026, y el mes a la fecha llega hasta ese día.
--             EsCierreMes marca la última semana cerrada de cada mes: la que muestra la página al
--             elegir ese Año y Mes.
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

, Elegible AS (
    SELECT
        *
        , YEAR(UltimoHabil) * 100 + MONTH(UltimoHabil) AS Mes
        , Fin > DATE '2026-09-30' AS EnCurso
    FROM Semana
    WHERE
        (AnioIso = 2026 AND SemanaIso BETWEEN 20 AND 40)
        OR (AnioIso = 2025 AND SemanaIso BETWEEN 28 AND 39)
)

SELECT
    AnioIso
    , SemanaIso
    , Habiles
    , Mes
    , EnCurso
    , AnioIso || '-S' || LPAD(CAST(SemanaIso AS VARCHAR), 2, '0') AS Clave
    , STRFTIME(Inicio, '%Y-%m-%d') AS Inicio
    , STRFTIME(Fin, '%Y-%m-%d') AS Fin
    , 'S' || LPAD(CAST(SemanaIso AS VARCHAR), 2, '0') || ', '
    || IF(MONTH(Inicio) = MONTH(Fin), STRFTIME(Inicio, '%d'), STRFTIME(Inicio, '%d/%m'))
    || ' al ' || STRFTIME(Fin, '%d/%m') AS Etiqueta
    , AnioIso = 2026 AS ConMeta
    , AnioIso = 2026 AND SemanaIso > 1 AS ConPy
    , STRFTIME(UltimoHabil, '%Y-%m-01') AS InicioMes
    , STRFTIME(UltimoHabil, '%Y-%m-%d') AS FinMes
    -- La semana en curso no cierra su mes: la página muestra la última semana cerrada.
    , NOT EnCurso
    AND SemanaIso = MAX(SemanaIso) FILTER (WHERE NOT EnCurso) OVER (PARTITION BY AnioIso, Mes) AS EsCierreMes
FROM Elegible
ORDER BY AnioIso, SemanaIso
