-- Propósito : compara el saldo de colocaciones de setiembre de 2026 con su meta, por zona y para la red (K7).
-- Entradas  : las vistas de banca de galeria.duckdb (cartera, plan, rubros y agencias).
-- Salidas   : una fila por zona y una de la red (Zona en NULL), con saldo, meta, avance y el avance mínimo
--             y máximo de sus agencias. Montos en millones de soles. La red suma toda la cartera del corte,
--             también la que no tiene meta de agencia (C8).
WITH Saldo AS (
    SELECT
        IdAgencia
        , SUM(Saldo) AS Saldo
    FROM banca_hecho_cartera
    WHERE IdFecha = 20260901
    GROUP BY ALL
)

, MetaSaldo AS (
    SELECT
        pln.IdAgencia
        , SUM(pln.Monto) AS Meta
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        rub.CodigoRubro = 'meta_saldo_colocaciones'
        AND pln.IdEscenario = 2
        AND pln.IdFecha = 20260901
    GROUP BY ALL
)

, Agencia AS (
    SELECT
        age.Zona
        , met.Meta
        , COALESCE(sal.Saldo, 0) AS Saldo
        , 100 * COALESCE(sal.Saldo, 0) / met.Meta AS AvanceAgenciaPct
    FROM Saldo AS sal
    FULL JOIN MetaSaldo AS met
        ON sal.IdAgencia = met.IdAgencia
    INNER JOIN banca_dim_agencia AS age
        ON COALESCE(sal.IdAgencia, met.IdAgencia) = age.IdAgencia
)

SELECT
    CAST(NULL AS VARCHAR) AS Zona
    , SUM(Saldo) AS Saldo
    , SUM(Meta) AS Meta
    , 100 * SUM(Saldo) / SUM(Meta) AS AvancePct
    , MIN(AvanceAgenciaPct) AS AvanceAgenciaMinimoPct
    , MAX(AvanceAgenciaPct) AS AvanceAgenciaMaximoPct
FROM Agencia
UNION ALL
-- Una zona sin meta de saldo (la sede central) no tiene avance que mostrar.
SELECT
    Zona
    , SUM(Saldo) AS Saldo
    , SUM(Meta) AS Meta
    , 100 * SUM(Saldo) / SUM(Meta) AS AvancePct
    , MIN(AvanceAgenciaPct) AS AvanceAgenciaMinimoPct
    , MAX(AvanceAgenciaPct) AS AvanceAgenciaMaximoPct
FROM Agencia
GROUP BY ALL
HAVING SUM(Meta) > 0
ORDER BY Zona NULLS FIRST
