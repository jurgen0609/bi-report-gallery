-- Propósito : calcula en SQL las cifras de control C1 a C12 del banco.
-- Entradas  : los marts de banca y banca_puente.
-- Salidas   : la vista banca_cifras; una fila por cifra.
WITH Real AS (
    SELECT
        res.IdFecha
        , rub.CodigoRubro
        , res.Monto
    FROM {{ ref('banca_hecho_resultado') }} AS res
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON res.IdRubro = rub.IdRubro
)

, Plan AS (
    SELECT
        pln.IdFecha
        , pln.IdEscenario
        , rub.CodigoRubro
        , rub.Tipo
        , pln.Monto
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON pln.IdRubro = rub.IdRubro
)

, CifraReal AS (
    SELECT
        SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20260101 AND 20260901) AS UtilidadNueveMeses
        , SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20250101 AND 20250901) AS UtilidadNueveMesesPrevio
        , SUM(Monto) FILTER (WHERE IdFecha BETWEEN 20250101 AND 20251201) AS UtilidadAnioPrevio
        , SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(Monto) FILTER (
            WHERE
            IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
    FROM Real
)

, CifraPlan AS (
    SELECT
        SUM(Monto) FILTER (
            WHERE IdEscenario = 2 AND Tipo = 'Resultado' AND IdFecha BETWEEN 20260101 AND 20260901
        ) AS UtilidadNueveMeses
        , SUM(Monto) FILTER (
            WHERE IdEscenario = 2 AND Tipo = 'Resultado' AND IdFecha BETWEEN 20260101 AND 20261201
        ) AS UtilidadAnio
        , SUM(Monto) FILTER (
            WHERE IdEscenario = 2 AND Tipo = 'Resultado' AND IdFecha BETWEEN 20250101 AND 20251201
        ) AS UtilidadAnioPrevio
        , SUM(Monto) FILTER (
            WHERE IdEscenario = 2 AND IdFecha = 20260901 AND CodigoRubro = 'meta_saldo_colocaciones'
        ) AS Colocaciones
        , SUM(Monto) FILTER (
            WHERE IdEscenario = 2 AND IdFecha = 20260901 AND CodigoRubro = 'meta_saldo_atrasada'
        ) AS Atrasada
        , SUM(Monto) FILTER (
            WHERE
            IdEscenario = 2
            AND IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS Gasto
        , SUM(Monto) FILTER (
            WHERE
            IdEscenario = 2
            AND IdFecha BETWEEN 20260101 AND 20260901
            AND CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS Ingreso
        , SUM(Monto) FILTER (
            WHERE IdEscenario = 3 AND Tipo = 'Resultado' AND IdFecha BETWEEN 20260101 AND 20260901
        ) AS UtilidadForecast
    FROM Plan
)

, CifraCartera AS (
    SELECT
        SUM(Saldo) AS Colocaciones
        , SUM(Saldo) FILTER (WHERE Estado IN ('Vencido', 'Judicial')) AS Atrasada
    FROM {{ ref('banca_hecho_cartera') }}
    WHERE IdFecha = 20260901
)

, PlanMensual AS (
    SELECT
        IdFecha // 100 AS Mes
        , SUM(Monto) AS Monto
    FROM Plan
    WHERE IdEscenario = 2 AND Tipo = 'Resultado' AND IdFecha BETWEEN 20260101 AND 20260901
    GROUP BY Mes
)

-- El plan del mes se reparte en partes iguales entre sus días hábiles.
, PlanDiario AS (
    SELECT pmn.Monto / COUNT(*) OVER (PARTITION BY pmn.Mes) AS Monto
    FROM PlanMensual AS pmn
    INNER JOIN {{ ref('banca_dim_fecha') }} AS fec
        ON
            pmn.Mes = fec.IdFecha // 100
            AND fec.EsDiaHabil
)

, CifraDesembolso AS (
    SELECT
        COUNT(*) AS Filas
        , SUM(Monto) AS Monto
    FROM {{ ref('banca_hecho_desembolso') }}
    WHERE IdFecha BETWEEN 20260101 AND 20260930
)

, Cifra (Codigo, Valor) AS (
    SELECT
        'c01_utilidad_ac_ene_set_2026'
        , UtilidadNueveMeses
    FROM CifraReal
    UNION ALL
    SELECT
        'c02_utilidad_ac_ene_set_2025'
        , UtilidadNueveMesesPrevio
    FROM CifraReal
    UNION ALL
    SELECT
        'c03_utilidad_ac_2025'
        , UtilidadAnioPrevio
    FROM CifraReal
    UNION ALL
    SELECT
        'c04_colocaciones_set_2026'
        , Colocaciones
    FROM CifraCartera
    UNION ALL
    SELECT
        'c05_cartera_atrasada_set_2026'
        , Atrasada
    FROM CifraCartera
    UNION ALL
    SELECT
        'c06_eficiencia_ac_pct'
        , ROUND(-Gasto / Ingreso * 100, 2)
    FROM CifraReal
    UNION ALL
    SELECT
        'c07_utilidad_pl_ene_set_2026'
        , UtilidadNueveMeses
    FROM CifraPlan
    UNION ALL
    SELECT
        'c07_colocaciones_pl_set_2026'
        , Colocaciones
    FROM CifraPlan
    UNION ALL
    SELECT
        'c07_morosidad_pl_pct'
        , ROUND(Atrasada / Colocaciones * 100, 2)
    FROM CifraPlan
    UNION ALL
    SELECT
        'c07_eficiencia_pl_pct'
        , ROUND(-Gasto / Ingreso * 100, 2)
    FROM CifraPlan
    UNION ALL
    SELECT
        'c07_utilidad_pl_2026'
        , UtilidadAnio
    FROM CifraPlan
    UNION ALL
    SELECT
        'c07_utilidad_pl_2025'
        , UtilidadAnioPrevio
    FROM CifraPlan
    UNION ALL
    SELECT
        'c08_patrimonio_ac_set_2026'
        , PatrimonioCierre
    FROM {{ ref('banca_hecho_patrimonio') }}
    WHERE IdFecha = 20260901 AND IdEscenario = 1
    UNION ALL
    SELECT
        'c09_plan_prorrateado_ene_set_2026'
        , ROUND(SUM(Monto), 2)
    FROM PlanDiario
    UNION ALL
    SELECT
        'c10_volumen'
        , ROUND(Volumen, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_mix'
        , ROUND(Mix, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_tasa'
        , ROUND(Tasa, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_riesgo'
        , ROUND(Riesgo, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_gastos'
        , ROUND(Gastos, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_otros'
        , ROUND(Otros, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c10_brecha_utilidad'
        , ROUND(BrechaUtilidad, 2)
    FROM {{ ref('banca_puente') }}
    UNION ALL
    SELECT
        'c11_desembolsos_filas_ene_set_2026'
        , Filas
    FROM CifraDesembolso
    UNION ALL
    SELECT
        'c11_desembolsos_monto_ene_set_2026'
        , Monto
    FROM CifraDesembolso
    UNION ALL
    SELECT
        'c12_utilidad_fc_ene_set_2026'
        , UtilidadForecast
    FROM CifraPlan
)

SELECT
    Codigo
    , CAST(Valor AS DECIMAL(38, 6)) AS Valor
FROM Cifra
