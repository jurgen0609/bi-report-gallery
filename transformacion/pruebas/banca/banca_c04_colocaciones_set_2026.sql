-- Propósito : exige la cifra C4 firmada: las colocaciones reales a setiembre de 2026.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c04_colocaciones_set_2026'
HAVING MAX(Valor) IS DISTINCT FROM 39716.97
