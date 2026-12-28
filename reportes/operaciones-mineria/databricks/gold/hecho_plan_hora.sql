-- Propósito : entrega el plan horario tal como se aprobó.
-- Entradas  : el catálogo plan_hora.
-- Salidas   : la tabla hecho_plan_hora; una fila por turno, hora y pala.
SELECT
    IdTurno
    , IdHora
    , IdPala
    , Toneladas
FROM plan_hora
