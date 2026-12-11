-- Propósito : desarma la meta de cada semana de 2026 del chip Semana en las partes de los meses que toca,
--             para explicar el prorrateo por días hábiles en «¿Cómo leer?».
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, rubros y plan).
-- Salidas   : una fila por semana y mes: la meta del mes, sus días hábiles, los de la semana en ese mes y
--             la parte que le toca a la semana. Montos en millones de soles.
WITH Dia AS (
    SELECT
        Fecha
        , EsDiaHabil
        , IdFecha // 100 AS Mes
        , ISOYEAR(Fecha) || '-S' || LPAD(CAST(WEEKOFYEAR(Fecha) AS VARCHAR), 2, '0') AS Clave
        , COUNT(*) FILTER (WHERE EsDiaHabil) OVER (PARTITION BY IdFecha // 100) AS HabilesMes
    FROM banca_dim_fecha
)

, MetaMes AS (
    SELECT
        pln.IdFecha // 100 AS Mes
        , SUM(pln.Monto) AS Meta
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        rub.CodigoRubro = 'meta_desembolsos'
        AND pln.IdEscenario = 2
    GROUP BY ALL
)

, Tramo AS (
    SELECT
        Clave
        , Mes
        , ANY_VALUE(HabilesMes) AS HabilesMes
        , COUNT(*) FILTER (WHERE EsDiaHabil) AS HabilesSemana
    FROM Dia
    WHERE
        Clave = '2026-S01'
        OR Clave BETWEEN '2026-S28' AND '2026-S40'
    GROUP BY ALL
)

SELECT
    tra.Clave
    , tra.Mes
    , mes.Meta AS MetaMes
    , tra.HabilesMes
    , tra.HabilesSemana
    , mes.Meta * tra.HabilesSemana / tra.HabilesMes AS Parte
FROM Tramo AS tra
INNER JOIN MetaMes AS mes
    ON tra.Mes = mes.Mes
ORDER BY tra.Clave, tra.Mes
