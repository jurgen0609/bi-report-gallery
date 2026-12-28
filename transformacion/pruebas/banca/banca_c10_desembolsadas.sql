-- Propósito : cifra C10, las solicitudes desembolsadas cuadran con los desembolsos por mes,
--             agencia y producto, en filas y en monto.
-- Entradas  : banca_hecho_solicitud y banca_hecho_desembolso.
-- Salidas   : una fila por celda que no cuadra; sin filas, la prueba pasa.
WITH Solicitada AS (
    SELECT
        IdAgencia
        , IdProducto
        , IdFechaDesembolso // 100 AS Mes
        , COUNT(*) AS Filas
        , SUM(MontoSolicitado) AS Monto
    FROM {{ ref('banca_hecho_solicitud') }}
    WHERE Estado = 'Desembolsada'
    GROUP BY Mes, IdAgencia, IdProducto
)

, Desembolsada AS (
    SELECT
        IdAgencia
        , IdProducto
        , IdFecha // 100 AS Mes
        , COUNT(*) AS Filas
        , SUM(Monto) AS Monto
    FROM {{ ref('banca_hecho_desembolso') }}
    GROUP BY Mes, IdAgencia, IdProducto
)

SELECT
    sol.Filas AS FilasSolicitud
    , des.Filas AS FilasDesembolso
    , sol.Monto AS MontoSolicitud
    , des.Monto AS MontoDesembolso
    , COALESCE(sol.Mes, des.Mes) AS Mes
    , COALESCE(sol.IdAgencia, des.IdAgencia) AS IdAgencia
    , COALESCE(sol.IdProducto, des.IdProducto) AS IdProducto
FROM Solicitada AS sol
FULL OUTER JOIN Desembolsada AS des
    ON
        sol.Mes = des.Mes
        AND sol.IdAgencia = des.IdAgencia
        AND sol.IdProducto = des.IdProducto
WHERE
    sol.Filas IS DISTINCT FROM des.Filas
    OR sol.Monto IS DISTINCT FROM des.Monto
