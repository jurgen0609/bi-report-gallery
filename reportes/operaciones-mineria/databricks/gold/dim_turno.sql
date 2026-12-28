-- Propósito : entrega los turnos del período.
-- Entradas  : el catálogo turno.
-- Salidas   : la tabla dim_turno; una fila por turno.
SELECT
    IdTurno
    , Fecha
    , Letra
    , NombreTurno
    , FechaHoraInicio
    , FechaHoraFin
    , EsReferencia
FROM turno
