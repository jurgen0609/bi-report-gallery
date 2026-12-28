-- Propósito : entrega las horas del turno, que son también las horas de corte.
-- Entradas  : el catálogo hora.
-- Salidas   : la tabla dim_hora; una fila por hora del turno.
SELECT
    IdHora
    , HoraTurnoA
    , CorteTurnoA
    , HoraTurnoB
    , CorteTurnoB
FROM hora
