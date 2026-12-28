-- Propósito : las cifras exactas coinciden con las que fija la spec de educación, secciones 8, 9 y 10.
-- Entradas  : educacion_cifras.
-- Salidas   : una fila por cifra esperada que falta o no coincide; sin filas, la prueba pasa.
WITH Esperada (Codigo, Valor) AS (
    VALUES
    ('c02_filas', 4424)
    , ('c02_columnas', 37)
    , ('c03_graduate', 2209)
    , ('c03_dropout', 1421)
    , ('c03_enrolled', 794)
    , ('c03_abandona', 1421)
    , ('c03_no_abandona', 3003)
    , ('c04_carreras', 17)
    , ('c04_carreras_con_dos_turnos', 0)
    , ('c04_carrera_9500', 766)
    , ('c04_carrera_9147', 380)
    , ('c04_carrera_9238', 355)
    , ('c04_carrera_9085', 337)
    , ('c04_carrera_9773', 331)
    , ('c04_carrera_9991', 268)
    , ('c04_carrera_9670', 268)
    , ('c04_carrera_9254', 252)
    , ('c04_carrera_9070', 226)
    , ('c04_carrera_171', 215)
    , ('c04_carrera_8014', 215)
    , ('c04_carrera_9003', 210)
    , ('c04_carrera_9853', 192)
    , ('c04_carrera_9119', 170)
    , ('c04_carrera_9130', 141)
    , ('c04_carrera_9556', 86)
    , ('c04_carrera_33', 12)
    , ('c08_marcados', 1270)
    , ('c08_bajo_mitad', 1028)
    , ('c08_sin_unidades', 180)
    , ('c08_pension_atrasada', 528)
    , ('c08_ambas', 286)
    , ('c09_genero_mujer', 2868)
    , ('c09_genero_hombre', 1556)
    , ('c09_nacionalidad_portuguesa', 4314)
    , ('c09_nacionalidad_otra', 110)
    , ('c09_internacional_no', 4314)
    , ('c09_internacional_si', 110)
    , ('c09_internacional_distinto_de_nacionalidad', 0)
    , ('c09_estado_civil_soltero', 3919)
    , ('c09_estado_civil_otro', 505)
    , ('c09_edad_19_o_menos', 1952)
    , ('c09_edad_20_a_24', 1334)
    , ('c09_edad_25_o_mas', 1138)
    , ('c09_beca_no', 3325)
    , ('c09_beca_si', 1099)
)

SELECT
    esp.Codigo
    , esp.Valor AS ValorEsperado
    , cif.Valor AS ValorSql
FROM Esperada AS esp
LEFT JOIN {{ ref('educacion_cifras') }} AS cif
    ON esp.Codigo = cif.Codigo
WHERE esp.Valor IS DISTINCT FROM cif.Valor
