-- Propósito : lista los contratos por vencer en los 90 días que siguen al corte, para el paginado.
-- Entradas  : persona, contrato, servicio y grupo, de datos/salud.
-- Salidas   : una fila por contrato vigente al 30/09/2026 que vence entre el 01/10/2026 y el 29/12/2026. NumeroContrato
--             es 1 en el primero de la persona y 2 en su renovación.
WITH Numerado AS (
    SELECT
        con.CodigoPersona
        , con.FechaInicio
        , con.FechaVencimiento
        , ROW_NUMBER() OVER (PARTITION BY con.CodigoPersona ORDER BY con.FechaInicio) AS NumeroContrato
    FROM contrato AS con
)

SELECT
    ser.IdServicio
    , ser.NombreServicio
    , grp.NombreGrupo
    , num.CodigoPersona
    , num.NumeroContrato
    , STRFTIME(num.FechaVencimiento, '%d/%m/%Y') AS Vencimiento
    , num.FechaVencimiento - DATE '2026-09-30' AS DiasQueFaltan
FROM Numerado AS num
INNER JOIN persona AS per
    ON num.CodigoPersona = per.CodigoPersona
INNER JOIN servicio AS ser
    ON per.IdServicio = ser.IdServicio
INNER JOIN grupo AS grp
    ON per.IdGrupo = grp.IdGrupo
WHERE
    (per.FechaSalida IS NULL OR per.FechaSalida > DATE '2026-09-30')
    AND num.FechaInicio <= DATE '2026-09-30'
    AND num.FechaVencimiento BETWEEN DATE '2026-10-01' AND DATE '2026-12-29'
ORDER BY
    ser.IdServicio
    , num.FechaVencimiento
    , num.CodigoPersona
