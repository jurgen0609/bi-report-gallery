-- Propósito : expone la tabla solicitud con sus nombres de modelo.
-- Entradas  : datos/banca/solicitud.parquet.
-- Salidas   : la vista stg_banca_solicitud; una fila por solicitud, con su estado al corte.
SELECT
    IdSolicitud
    , CodigoSolicitud
    , IdAgencia
    , IdEjecutivo
    , IdProducto
    , IdSegmento
    , IdFechaIngreso
    , IdFechaDecision
    , IdFechaDesembolso
    , IdDesembolso
    , Estado
    , MontoSolicitado
    , DiasRespuesta
FROM {{ source('banca', 'solicitud') }}
