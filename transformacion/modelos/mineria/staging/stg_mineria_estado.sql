-- Propósito : expone los intervalos de estado con sus nombres de modelo.
-- Entradas  : datos/mineria/estado.parquet.
-- Salidas   : la vista stg_mineria_estado; una fila por intervalo de un equipo en un estado.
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
FROM {{ source('mineria', 'estado') }}
