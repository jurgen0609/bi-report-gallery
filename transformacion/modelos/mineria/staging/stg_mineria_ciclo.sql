-- Propósito : expone los ciclos de camión con sus nombres de modelo.
-- Entradas  : datos/mineria/ciclo.parquet.
-- Salidas   : la vista stg_mineria_ciclo; una fila por ciclo que terminó su carga.
SELECT
    IdTurno
    , IdEquipo
    , IdPala
    , IdDestino
    , IdHora
    , Material
    , FechaHoraLlegadaPala
    , FechaHoraInicioCarga
    , FechaHoraFinCarga
    , FechaHoraLlegadaDestino
    , FechaHoraFinDescarga
    , MinutosColaPala
    , MinutosCarga
    , MinutosAcarreo
    , MinutosColaDestino
    , MinutosDescarga
    , MinutosRetorno
    , Toneladas
FROM {{ source('mineria', 'ciclo') }}
