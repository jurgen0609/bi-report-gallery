-- Propósito : cuenta los camiones del turno de referencia por estado en el minuto de cada corte, para K5 y su
--             desglose.
-- Entradas  : las vistas dim_turno, dim_equipo, dim_categoria, dim_causa y
--             hecho_estado_corte de los Parquet de gold.
-- Salidas   : una fila por hora de corte y causa con camiones en ella, con su categoría de GMG y la cantidad.
SELECT
    est.IdHora
    , cat.NombreCategoria AS Categoria
    , cau.NombreCausa AS Causa
    , COUNT(*) AS Camiones
FROM hecho_estado_corte AS est
INNER JOIN dim_turno AS tur
    ON est.IdTurno = tur.IdTurno
INNER JOIN dim_equipo AS equ
    ON est.IdEquipo = equ.IdEquipo
INNER JOIN dim_categoria AS cat
    ON est.IdCategoria = cat.IdCategoria
INNER JOIN dim_causa AS cau
    ON est.IdCausa = cau.IdCausa
WHERE
    tur.EsReferencia
    AND equ.Tipo = 'Camión'
GROUP BY est.IdHora, cat.NombreCategoria, cau.NombreCausa
ORDER BY est.IdHora ASC, Camiones DESC, cau.NombreCausa ASC
