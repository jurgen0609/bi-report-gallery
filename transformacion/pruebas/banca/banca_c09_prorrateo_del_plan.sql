-- Propósito : cifra C9, en cada mes cerrado el plan prorrateado por día hábil suma el plan del mes.
-- Entradas  : banca_hecho_plan, banca_dim_rubro y banca_dim_fecha.
-- Salidas   : una fila por mes que no cierra; sin filas, la prueba pasa.
WITH PlanMensual AS (
    SELECT
        pln.IdFecha // 100 AS Mes
        , SUM(pln.Monto) AS Monto
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND rub.Tipo = 'Resultado'
        AND pln.IdFecha BETWEEN 20250101 AND 20260901
    GROUP BY Mes
)

, DiasHabiles AS (
    SELECT
        IdFecha // 100 AS Mes
        , COUNT(*) AS Dias
    FROM {{ ref('banca_dim_fecha') }}
    WHERE EsDiaHabil
    GROUP BY Mes
)

, PlanDiario AS (
    SELECT
        pmn.Mes
        , pmn.Monto / dhb.Dias AS Monto
    FROM PlanMensual AS pmn
    INNER JOIN DiasHabiles AS dhb
        ON pmn.Mes = dhb.Mes
    INNER JOIN {{ ref('banca_dim_fecha') }} AS fec
        ON
            pmn.Mes = fec.IdFecha // 100
            AND fec.EsDiaHabil
)

, Prorrateado AS (
    SELECT
        Mes
        , SUM(Monto) AS Monto
    FROM PlanDiario
    GROUP BY Mes
)

SELECT
    pmn.Mes
    , pmn.Monto AS PlanDelMes
    , pro.Monto AS SumaDiaria
FROM PlanMensual AS pmn
LEFT JOIN Prorrateado AS pro
    ON pmn.Mes = pro.Mes
WHERE ROUND(pro.Monto, 4) IS DISTINCT FROM pmn.Monto
