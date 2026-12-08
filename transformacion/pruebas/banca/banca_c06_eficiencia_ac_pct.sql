-- Propósito : exige la cifra C6 firmada: la eficiencia real de enero a setiembre de 2026.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c06_eficiencia_ac_pct'
HAVING MAX(Valor) IS DISTINCT FROM 41.27
