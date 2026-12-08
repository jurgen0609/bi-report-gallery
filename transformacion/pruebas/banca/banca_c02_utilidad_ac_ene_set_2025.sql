-- Propósito : exige la cifra C2 firmada: la utilidad real de enero a setiembre de 2025.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c02_utilidad_ac_ene_set_2025'
HAVING MAX(Valor) IS DISTINCT FROM 1067.41
