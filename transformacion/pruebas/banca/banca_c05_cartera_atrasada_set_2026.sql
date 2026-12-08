-- Propósito : exige la cifra C5 firmada: la cartera atrasada a setiembre de 2026.
-- Entradas  : banca_cifras.
-- Salidas   : una fila si la cifra falta o no coincide; sin filas, la prueba pasa.
SELECT MAX(Valor) AS Valor
FROM {{ ref('banca_cifras') }}
WHERE Codigo = 'c05_cartera_atrasada_set_2026'
HAVING MAX(Valor) IS DISTINCT FROM 1096.19
