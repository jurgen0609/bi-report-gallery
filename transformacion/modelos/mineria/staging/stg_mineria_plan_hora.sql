-- Propósito : expone el plan horario con sus nombres de modelo.
-- Entradas  : datos/mineria/plan_hora.parquet.
-- Salidas   : la vista stg_mineria_plan_hora; una fila por turno, hora y pala.
SELECT
    IdTurno
    , IdHora
    , IdPala
    , Toneladas
FROM {{ source('mineria', 'plan_hora') }}
