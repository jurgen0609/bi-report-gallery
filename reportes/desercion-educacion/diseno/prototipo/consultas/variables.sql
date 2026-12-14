-- Propósito : da la etiqueta, la frase, la familia y la clase de cada variable del modelo, para las razones
--             frecuentes, el titular y los pesos (D38).
-- Entradas  : las vistas educacion_hecho_peso y educacion_dim_variable de galeria.duckdb.
-- Salidas   : una fila por variable del modelo completo (26), con su peso.
SELECT
    pes.Variable
    , fic.Etiqueta
    , fic.Frase
    , fic.Familia
    , fic.Atendible
    , pes.Peso
FROM educacion_hecho_peso AS pes
LEFT JOIN educacion_dim_variable AS fic
    ON pes.Variable = fic.Variable
WHERE pes.Modelo = 'completo'
ORDER BY pes.Peso DESC, pes.Variable ASC
