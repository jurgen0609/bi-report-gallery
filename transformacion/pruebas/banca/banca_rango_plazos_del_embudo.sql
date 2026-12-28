-- Propósito : los días de respuesta y de la aprobación al desembolso caen en el rango de su
--             producto, contados en días hábiles.
-- Entradas  : banca_hecho_solicitud, banca_dim_fecha y stg_banca_parametro_solicitud.
-- Salidas   : una fila por solicitud fuera de rango; sin filas, la prueba pasa.
WITH DiaHabil AS (
    SELECT
        IdFecha
        , ROW_NUMBER() OVER (ORDER BY IdFecha) AS Posicion
    FROM {{ ref('banca_dim_fecha') }}
    WHERE EsDiaHabil
)

SELECT
    sol.IdSolicitud
    , sol.DiasRespuesta
    , des.Posicion - dcs.Posicion AS DiasDesembolso
FROM {{ ref('banca_hecho_solicitud') }} AS sol
INNER JOIN {{ ref('stg_banca_parametro_solicitud') }} AS par
    ON sol.IdProducto = par.IdProducto
INNER JOIN DiaHabil AS ing
    ON sol.IdFechaIngreso = ing.IdFecha
INNER JOIN DiaHabil AS dcs
    ON sol.IdFechaDecision = dcs.IdFecha
LEFT JOIN DiaHabil AS des
    ON sol.IdFechaDesembolso = des.IdFecha
WHERE
    sol.DiasRespuesta <> dcs.Posicion - ing.Posicion
    OR sol.DiasRespuesta NOT BETWEEN par.RespuestaMinimaDias AND par.RespuestaMaximaDias
    OR des.Posicion - dcs.Posicion NOT BETWEEN par.DesembolsoMinimoDias AND par.DesembolsoMaximoDias
