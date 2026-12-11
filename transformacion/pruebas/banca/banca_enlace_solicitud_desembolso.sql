-- Propósito : cada operación tiene una sola solicitud desembolsada, con su misma agencia,
--             ejecutivo, producto, segmento, fecha y monto.
-- Entradas  : banca_hecho_solicitud y banca_hecho_desembolso.
-- Salidas   : una fila por operación sin solicitud igual; sin filas, la prueba pasa.
SELECT des.IdDesembolso
FROM {{ ref('banca_hecho_desembolso') }} AS des
LEFT JOIN {{ ref('banca_hecho_solicitud') }} AS sol
    ON des.IdDesembolso = sol.IdDesembolso
WHERE
    sol.IdSolicitud IS NULL
    OR sol.Estado <> 'Desembolsada'
    OR sol.IdAgencia <> des.IdAgencia
    OR sol.IdEjecutivo <> des.IdEjecutivo
    OR sol.IdProducto <> des.IdProducto
    OR sol.IdSegmento <> des.IdSegmento
    OR sol.IdFechaDesembolso IS DISTINCT FROM des.IdFecha
    OR sol.MontoSolicitado <> des.Monto
