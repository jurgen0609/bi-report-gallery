-- Propósito : junta las cifras de control que dbt calcula en SQL desde el gold, para el overlay «Origen y cifras
--             de control».
-- Entradas  : las vistas educacion_cifras y educacion_cifras_modelo de galeria.duckdb.
-- Salidas   : una fila por cifra, con el código del manifiesto (generadores/educacion o ml/desercion) y su valor.
SELECT
    Codigo
    , Valor
FROM educacion_cifras
UNION ALL
SELECT
    Codigo
    , Valor
FROM educacion_cifras_modelo
ORDER BY Codigo
