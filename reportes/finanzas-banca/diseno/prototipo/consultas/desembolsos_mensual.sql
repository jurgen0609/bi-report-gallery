-- Propósito : compara los desembolsos de cada mes de enero a setiembre de 2026 con su meta.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de desembolso y plan, fechas y rubros).
-- Salidas   : una fila por mes, con el monto real, la meta y sus acumulados en millones de soles.
WITH Ejecutado AS (
    SELECT
        fch.NumeroMes AS Mes
        , SUM(dsm.Monto) AS Monto
    FROM banca_hecho_desembolso AS dsm
    INNER JOIN banca_dim_fecha AS fch
        ON dsm.IdFecha = fch.IdFecha
    WHERE dsm.IdFecha BETWEEN 20260101 AND 20260930
    GROUP BY fch.NumeroMes
)

, Meta AS (
    SELECT
        fch.NumeroMes AS Mes
        , SUM(pln.Monto) AS Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    INNER JOIN banca_dim_fecha AS fch
        ON pln.IdFecha = fch.IdFecha
    WHERE
        pln.IdEscenario = 2
        AND rub.CodigoRubro = 'meta_desembolsos'
        AND pln.IdFecha BETWEEN 20260101 AND 20260901
    GROUP BY fch.NumeroMes
)

SELECT
    rea.Mes
    , rea.Monto AS Ejecutado
    , mta.Monto AS Meta
    , SUM(rea.Monto) OVER (ORDER BY rea.Mes ROWS UNBOUNDED PRECEDING) AS EjecutadoAcumulado
    , SUM(mta.Monto) OVER (ORDER BY rea.Mes ROWS UNBOUNDED PRECEDING) AS MetaAcumulada
FROM Ejecutado AS rea
INNER JOIN Meta AS mta
    ON rea.Mes = mta.Mes
ORDER BY rea.Mes
