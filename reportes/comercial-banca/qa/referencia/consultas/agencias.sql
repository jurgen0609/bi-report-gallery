-- Propósito : calcula el avance de cada agencia en la semana y en el mes a la fecha, para el ranking de
--             agencias de la zona elegida.
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, agencias, rubros, plan y desembolsos).
-- Salidas   : una fila por semana de cierre de julio, agosto y setiembre de 2026 y de setiembre de 2025,
--             y agencia, sin la sede central. El ranking ordena por los millones que faltan en el mes a
--             la fecha; 2025 no tiene meta y ordena por el monto, con la meta y los avances en NULL.
--             Montos en millones de soles y avances en puntos porcentuales. El mes a la fecha es el del
--             último día hábil de la semana, hasta ese día.
WITH Dia AS (
    SELECT
        Fecha
        , EsDiaHabil
        , IdFecha // 100 AS Mes
        , COUNT(*) FILTER (WHERE EsDiaHabil) OVER (PARTITION BY IdFecha // 100) AS HabilesMes
    FROM banca_dim_fecha
)

, Semana AS (
    SELECT
        ISOYEAR(Fecha) || '-S' || LPAD(CAST(WEEKOFYEAR(Fecha) AS VARCHAR), 2, '0') AS Clave
        , ISOYEAR(Fecha) = 2026 AS ConMeta
        , MIN(Fecha) AS Inicio
        , LEAST(MAX(Fecha), DATE '2026-09-30') AS Corte
        , DATE_TRUNC('month', MAX(Fecha) FILTER (WHERE EsDiaHabil AND Fecha <= DATE '2026-09-30')) AS InicioMes
        , MAX(Fecha) FILTER (WHERE EsDiaHabil AND Fecha <= DATE '2026-09-30') AS FinMes
    FROM banca_dim_fecha
    GROUP BY ISOYEAR(Fecha), WEEKOFYEAR(Fecha)
    HAVING
        (ISOYEAR(Fecha) = 2026 AND WEEKOFYEAR(Fecha) IN (31, 35, 39))
        OR (ISOYEAR(Fecha) = 2025 AND WEEKOFYEAR(Fecha) = 39)
)

, MetaDia AS (
    SELECT
        dia.Fecha
        , pln.IdAgencia
        , pln.Monto / dia.HabilesMes AS Meta
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    INNER JOIN Dia AS dia
        ON pln.IdFecha // 100 = dia.Mes
    WHERE
        rub.CodigoRubro = 'meta_desembolsos'
        AND pln.IdEscenario = 2
        AND dia.EsDiaHabil
)

, RealDia AS (
    SELECT
        fch.Fecha
        , des.IdAgencia
        , des.Monto
    FROM banca_hecho_desembolso AS des
    INNER JOIN banca_dim_fecha AS fch
        ON des.IdFecha = fch.IdFecha
)

, Movimiento AS (
    SELECT
        sem.Clave
        , rea.IdAgencia
        , IF(rea.Fecha >= sem.Inicio, rea.Monto, 0) AS Monto
        , IF(rea.Fecha BETWEEN sem.InicioMes AND sem.FinMes, rea.Monto, 0) AS MontoMes
        , 0 AS Meta
        , 0 AS MetaMes
    FROM RealDia AS rea
    INNER JOIN Semana AS sem
        ON rea.Fecha BETWEEN LEAST(sem.Inicio, sem.InicioMes) AND sem.Corte
    UNION ALL
    SELECT
        sem.Clave
        , met.IdAgencia
        , 0 AS Monto
        , 0 AS MontoMes
        , IF(met.Fecha >= sem.Inicio, met.Meta, 0) AS Meta
        , IF(met.Fecha BETWEEN sem.InicioMes AND sem.FinMes, met.Meta, 0) AS MetaMes
    FROM MetaDia AS met
    INNER JOIN Semana AS sem
        ON met.Fecha BETWEEN LEAST(sem.Inicio, sem.InicioMes) AND sem.Corte
)

, Agregado AS (
    SELECT
        Clave
        , IdAgencia
        , SUM(Monto) AS Monto
        , SUM(Meta) AS Meta
        , SUM(MontoMes) AS MontoMes
        , SUM(MetaMes) AS MetaMes
    FROM Movimiento
    GROUP BY ALL
)

SELECT
    agr.Clave
    , age.CodigoAgencia
    , age.NombreAgencia
    , age.Zona
    , agr.Monto
    , agr.MontoMes
    , IF(sem.ConMeta, agr.MetaMes, NULL) AS MetaMes
    , IF(sem.ConMeta, 100 * agr.Monto / NULLIF(agr.Meta, 0), NULL) AS AvanceSemanaPct
    , IF(sem.ConMeta, 100 * agr.MontoMes / NULLIF(agr.MetaMes, 0), NULL) AS AvanceMesPct
FROM Agregado AS agr
INNER JOIN banca_dim_agencia AS age
    ON agr.IdAgencia = age.IdAgencia
INNER JOIN Semana AS sem
    ON agr.Clave = sem.Clave
WHERE NOT age.EsSede
ORDER BY agr.Clave, age.CodigoAgencia
