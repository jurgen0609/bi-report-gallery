-- Propósito : exige la cifra C3 firmada: la utilidad real de 2025.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c03_utilidad_ac_2025'
HAVING MAX(Valor) IS DISTINCT FROM 1414.71
