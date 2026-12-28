-- Propósito : compara las cifras calculadas en SQL con las que calculó el generador en Python.
-- Entradas  : un modelo con las columnas Codigo y Valor; generadores/<sector>/manifiesto.json o el
--             manifiesto que se indique en ruta, en la sección que se compara (totales, si no se indica).
-- Salidas   : una fila por cifra que falta o no coincide; sin filas, la prueba pasa.
{% test cifras_igual_al_manifiesto(model, sector=none, seccion='totales', ruta=none) %}

{% set manifiesto = ruta or var('ruta_generadores') ~ '/' ~ sector ~ '/manifiesto.json' %}

WITH Manifiesto AS (
    SELECT CAST(content AS JSON) -> '{{ seccion }}' AS Totales
    FROM read_text('{{ manifiesto }}')
),

Esperado AS (
    SELECT
        cod.Codigo
        , CAST(json_extract_string(man.Totales, '$.' || cod.Codigo || '.valor') AS DECIMAL(38, 6)) AS Valor
    FROM Manifiesto AS man, UNNEST(json_keys(man.Totales)) AS cod (Codigo)
)

SELECT
    COALESCE(esp.Codigo, cal.Codigo) AS Codigo
    , esp.Valor AS ValorManifiesto
    , cal.Valor AS ValorSql
FROM Esperado AS esp
FULL OUTER JOIN {{ model }} AS cal
    ON esp.Codigo = cal.Codigo
WHERE esp.Valor IS DISTINCT FROM cal.Valor

{% endtest %}
