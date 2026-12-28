-- Propósito : avisa si el volumen de un hecho se aleja del documentado en los ADR 0007 y 0018.
-- Entradas  : los siete hechos de banca.
-- Salidas   : una fila por hecho fuera de su banda; es un aviso, no detiene la construcción.
{{ config(severity='warn') }}

WITH Banda (Hecho, Minimo, Maximo) AS (
    VALUES
    ('desembolso', 1100000, 1300000)
    , ('cartera', 280000, 350000)
    , ('resultado', 70000, 90000)
    , ('plan', 165000, 205000)
    , ('patrimonio', 55, 62)
    , ('solicitud', 2100000, 2500000)
    , ('solicitud_dia', 1000000, 2300000)
)

, Conteo AS (
    SELECT
        'desembolso' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_desembolso') }}
    UNION ALL
    SELECT
        'cartera' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_cartera') }}
    UNION ALL
    SELECT
        'resultado' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_resultado') }}
    UNION ALL
    SELECT
        'plan' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_plan') }}
    UNION ALL
    SELECT
        'patrimonio' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_patrimonio') }}
    UNION ALL
    SELECT
        'solicitud' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_solicitud') }}
    UNION ALL
    SELECT
        'solicitud_dia' AS Hecho
        , COUNT(*) AS Filas
    FROM {{ ref('banca_hecho_solicitud_dia') }}
)

SELECT
    bnd.Hecho
    , cnt.Filas
    , bnd.Minimo
    , bnd.Maximo
FROM Banda AS bnd
INNER JOIN Conteo AS cnt
    ON bnd.Hecho = cnt.Hecho
WHERE cnt.Filas NOT BETWEEN bnd.Minimo AND bnd.Maximo
