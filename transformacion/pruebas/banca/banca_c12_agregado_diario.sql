-- Propósito : cifra C12, el agregado diario suma exacto el hecho de solicitudes.
-- Entradas  : banca_hecho_solicitud, banca_hecho_solicitud_dia y stg_banca_parametro_solicitud.
-- Salidas   : una fila por celda del grano que no cuadra; sin filas, la prueba pasa.
WITH Detalle AS (
    SELECT
        sol.IdFechaIngreso AS IdFecha
        , sol.IdAgencia
        , sol.IdEjecutivo
        , sol.IdProducto
        , sol.IdSegmento
        , sol.Estado
        , COUNT(*) AS Solicitudes
        , SUM(sol.MontoSolicitado) AS Monto
        , SUM(CASE WHEN sol.Estado = 'Desembolsada' THEN sol.MontoSolicitado ELSE 0 END)
            AS Desembolsado
        , COALESCE(SUM(sol.DiasRespuesta), 0) AS Dias
        , COUNT(*) FILTER (WHERE sol.DiasRespuesta <= par.EstandarDias) AS EnEstandar
    FROM {{ ref('banca_hecho_solicitud') }} AS sol
    INNER JOIN {{ ref('stg_banca_parametro_solicitud') }} AS par
        ON sol.IdProducto = par.IdProducto
    GROUP BY
        sol.IdFechaIngreso, sol.IdAgencia, sol.IdEjecutivo, sol.IdProducto, sol.IdSegmento, sol.Estado
)

SELECT
    det.Solicitudes AS SolicitudesDetalle
    , dia.NumeroSolicitudes AS SolicitudesDia
    , COALESCE(det.IdFecha, dia.IdFecha) AS IdFecha
    , COALESCE(det.IdEjecutivo, dia.IdEjecutivo) AS IdEjecutivo
FROM Detalle AS det
FULL OUTER JOIN {{ ref('banca_hecho_solicitud_dia') }} AS dia
    ON
        det.IdFecha = dia.IdFecha
        AND det.IdAgencia = dia.IdAgencia
        AND det.IdEjecutivo = dia.IdEjecutivo
        AND det.IdProducto = dia.IdProducto
        AND det.IdSegmento = dia.IdSegmento
        AND det.Estado = dia.Estado
WHERE
    det.Solicitudes IS DISTINCT FROM dia.NumeroSolicitudes
    OR det.Monto IS DISTINCT FROM dia.MontoSolicitado
    OR det.Desembolsado IS DISTINCT FROM dia.MontoDesembolsado
    OR det.Dias IS DISTINCT FROM dia.DiasRespuestaTotal
    OR det.EnEstandar IS DISTINCT FROM dia.DecididasEnEstandar
