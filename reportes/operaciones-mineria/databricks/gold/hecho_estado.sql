-- Propósito : entrega los intervalos de estado de cada equipo.
-- Entradas  : estado.
-- Salidas   : la tabla hecho_estado; una fila por intervalo de un equipo.
SELECT
    IdTurno
    , IdEquipo
    , IdCategoria
    , IdCausa
    , Lugar
    , FechaHoraInicio
    , FechaHoraFin
    , FechaHoraFinPrevisto
    , Minutos
FROM estado
