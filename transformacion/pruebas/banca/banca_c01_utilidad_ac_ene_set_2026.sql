-- Propósito : exige la cifra C1 firmada: la utilidad real de enero a setiembre de 2026.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c01_utilidad_ac_ene_set_2026'
HAVING MAX(Valor) IS DISTINCT FROM 1237.61
