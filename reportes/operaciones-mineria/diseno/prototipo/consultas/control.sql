-- Propósito : trae las cifras de control C1 a C13 como las calcula dbt, para el overlay de origen.
-- Entradas  : la vista mineria_cifras de galeria.duckdb.
-- Salidas   : una fila por cifra, con su código del manifiesto y su valor.
SELECT
    Codigo
    , Valor
FROM mineria_cifras
ORDER BY Codigo
