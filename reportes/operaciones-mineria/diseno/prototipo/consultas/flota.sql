-- Propósito : cuenta los camiones del turno de referencia por estado en el minuto de cada corte, para K5 y su
--             desglose.
-- Entradas  : las vistas mineria_dim_turno, mineria_dim_equipo, mineria_dim_categoria, mineria_dim_causa y
--             mineria_hecho_estado_corte de galeria.duckdb.
-- Salidas   : una fila por hora de corte y causa con camiones en ella, con su categoría de GMG y la cantidad.
SELECT
    est.IdHora
    , cat.NombreCategoria AS Categoria
    , cau.NombreCausa AS Causa
    , COUNT(*) AS Camiones
FROM mineria_hecho_estado_corte AS est
INNER JOIN mineria_dim_turno AS tur
    ON est.IdTurno = tur.IdTurno
INNER JOIN mineria_dim_equipo AS equ
    ON est.IdEquipo = equ.IdEquipo
INNER JOIN mineria_dim_categoria AS cat
    ON est.IdCategoria = cat.IdCategoria
INNER JOIN mineria_dim_causa AS cau
    ON est.IdCausa = cau.IdCausa
WHERE
    tur.EsReferencia
    AND equ.Tipo = 'Camión'
GROUP BY est.IdHora, cat.NombreCategoria, cau.NombreCausa
ORDER BY est.IdHora ASC, Camiones DESC, cau.NombreCausa ASC
