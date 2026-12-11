-- Propósito : calcula en SQL las cifras de control C1 a C8 de Comercial.
-- Entradas  : banca_dim_fecha, banca_dim_agencia, banca_dim_producto, banca_dim_rubro, banca_hecho_plan,
--             banca_hecho_desembolso y banca_hecho_cartera.
-- Salidas   : la vista banca_cifras_comercial; una fila por cifra. Montos en millones de soles y avances
--             en puntos porcentuales, con los decimales que firma la spec.
WITH Dia AS (
    SELECT
        IdFecha
        , Fecha
        , EsDiaHabil
        , IdFecha // 100 AS Mes
        , ISOYEAR(Fecha) AS AnioIso
        , WEEKOFYEAR(Fecha) AS SemanaIso
        , COUNT(*) FILTER (WHERE EsDiaHabil) OVER (PARTITION BY IdFecha // 100) AS HabilesMes
    FROM {{ ref('banca_dim_fecha') }}
)

-- El plan vive al mes: la meta de un día hábil es la del mes entre sus días hábiles.
, MetaDia AS (
    SELECT
        dia.IdFecha
        , dia.Mes
        , dia.AnioIso
        , dia.SemanaIso
        , pln.IdAgencia
        , pln.IdProducto
        , pln.Monto / dia.HabilesMes AS Meta
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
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
        dia.IdFecha
        , dia.Mes
        , dia.AnioIso
        , dia.SemanaIso
        , des.IdAgencia
        , des.IdProducto
        , des.Monto
    FROM {{ ref('banca_hecho_desembolso') }} AS des
    INNER JOIN Dia AS dia
        ON des.IdFecha = dia.IdFecha
)

-- La semana en curso lleva su meta completa y su meta a la fecha, hasta el corte del 30/09/2026.
, MetaSemana AS (
    SELECT
        AnioIso
        , SemanaIso
        , SUM(Meta) AS Meta
        , SUM(Meta) FILTER (WHERE IdFecha <= 20260930) AS MetaCorte
        , SUM(Meta) FILTER (WHERE Mes = 202609) AS MetaSetiembre
        , SUM(Meta) FILTER (WHERE Mes = 202610) AS MetaOctubre
    FROM MetaDia
    GROUP BY ALL
)

, RealSemana AS (
    SELECT
        AnioIso
        , SemanaIso
        , SUM(Monto) AS Monto
        , COUNT(*) AS Operaciones
    FROM RealDia
    GROUP BY ALL
)

, Semana AS (
    SELECT
        rea.AnioIso
        , rea.SemanaIso
        , rea.Monto
        , rea.Operaciones
        , met.Meta
        , met.MetaCorte
        , met.MetaSetiembre
        , met.MetaOctubre
        , 100 * rea.Monto / met.MetaCorte AS AvancePct
    FROM RealSemana AS rea
    LEFT JOIN MetaSemana AS met
        ON
            rea.AnioIso = met.AnioIso
            AND rea.SemanaIso = met.SemanaIso
)

, Cerrada AS (
    SELECT
        act.Monto
        , act.Operaciones
        , act.Meta
        , act.AvancePct
        , ant.Monto AS MontoAnterior
    FROM Semana AS act
    INNER JOIN Semana AS ant
        ON act.SemanaIso = ant.SemanaIso
    WHERE
        act.AnioIso = 2026
        AND act.SemanaIso = 39
        AND ant.AnioIso = 2025
)

, EnCurso AS (
    SELECT *
    FROM Semana
    WHERE
        AnioIso = 2026
        AND SemanaIso = 40
)

, RealMesCorte AS (
    SELECT
        SUM(Monto) AS Monto
        , COUNT(*) AS Operaciones
    FROM RealDia
    WHERE Mes = 202609
)

, MetaMesCorte AS (
    SELECT SUM(Meta) AS Meta
    FROM MetaDia
    WHERE Mes = 202609
)

, MesCorte AS (
    SELECT
        rea.Monto
        , rea.Operaciones
        , met.Meta
    FROM RealMesCorte AS rea
    CROSS JOIN MetaMesCorte AS met
)

-- Meta y real de la S39 en filas comunes: un ámbito sin meta, como «Sin producto», no tiene avance.
, MovimientoCerrada AS (
    SELECT
        IdAgencia
        , IdProducto
        , Meta
        , 0 AS Monto
    FROM MetaDia
    WHERE
        AnioIso = 2026
        AND SemanaIso = 39
    UNION ALL
    SELECT
        IdAgencia
        , IdProducto
        , 0 AS Meta
        , Monto
    FROM RealDia
    WHERE
        AnioIso = 2026
        AND SemanaIso = 39
)

, ZonaCerrada AS (
    SELECT
        age.Zona
        , SUM(mov.Meta) AS Meta
        , SUM(mov.Monto) AS Monto
    FROM MovimientoCerrada AS mov
    INNER JOIN {{ ref('banca_dim_agencia') }} AS age
        ON mov.IdAgencia = age.IdAgencia
    WHERE NOT age.EsSede
    GROUP BY ALL
)

, ProductoCerrada AS (
    SELECT
        prd.NombreProducto
        , SUM(mov.Meta) AS Meta
        , SUM(mov.Monto) AS Monto
    FROM MovimientoCerrada AS mov
    INNER JOIN {{ ref('banca_dim_producto') }} AS prd
        ON mov.IdProducto = prd.IdProducto
    GROUP BY ALL
    HAVING SUM(mov.Meta) > 0
)

-- K7 toma la foto de fin de setiembre: la cartera y el plan guardan el mes en su primer día.
, SaldoAgencia AS (
    SELECT
        IdAgencia
        , SUM(Saldo) AS Saldo
    FROM {{ ref('banca_hecho_cartera') }}
    WHERE IdFecha = 20260901
    GROUP BY ALL
)

, MetaSaldoAgencia AS (
    SELECT
        pln.IdAgencia
        , SUM(pln.Monto) AS Meta
    FROM {{ ref('banca_hecho_plan') }} AS pln
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        rub.CodigoRubro = 'meta_saldo_colocaciones'
        AND pln.IdEscenario = 2
        AND pln.IdFecha = 20260901
    GROUP BY ALL
)

, AvanceAgencia AS (
    SELECT
        SUM(met.Meta) AS Meta
        , MIN(100 * COALESCE(sal.Saldo, 0) / met.Meta) AS AvanceMinimoPct
        , MAX(100 * COALESCE(sal.Saldo, 0) / met.Meta) AS AvanceMaximoPct
    FROM MetaSaldoAgencia AS met
    LEFT JOIN SaldoAgencia AS sal
        ON met.IdAgencia = sal.IdAgencia
)

-- El saldo total incluye toda la cartera del corte, también la que no tiene meta de agencia.
, SaldoTotal AS (
    SELECT SUM(Saldo) AS Saldo
    FROM SaldoAgencia
)

, Colocaciones AS (
    SELECT
        sal.Saldo
        , ava.Meta
        , ava.AvanceMinimoPct
        , ava.AvanceMaximoPct
    FROM AvanceAgencia AS ava
    CROSS JOIN SaldoTotal AS sal
)

, Cifra AS (
    SELECT
        'c01_meta_s40' AS Codigo
        , ROUND(ROUND(Meta, 6), 1) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c01_meta_s40_setiembre' AS Codigo
        , ROUND(ROUND(MetaSetiembre, 6), 2) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c01_meta_s40_octubre' AS Codigo
        , ROUND(ROUND(MetaOctubre, 6), 2) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c02_desembolsos_s39' AS Codigo
        , ROUND(Monto, 1) AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c02_meta_s39' AS Codigo
        , ROUND(ROUND(Meta, 6), 1) AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c02_avance_s39_pct' AS Codigo
        , ROUND(ROUND(AvancePct, 6), 1) AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c02_operaciones_s39' AS Codigo
        , Operaciones AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c02_desembolsos_s39_2025' AS Codigo
        , ROUND(MontoAnterior, 1) AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c02_variacion_py_s39_pct' AS Codigo
        , ROUND(ROUND(100 * Monto / MontoAnterior - 100, 6), 1) AS Valor
    FROM Cerrada
    UNION ALL
    SELECT
        'c03_desembolsos_s40' AS Codigo
        , ROUND(Monto, 1) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c03_meta_a_la_fecha_s40' AS Codigo
        , ROUND(ROUND(MetaCorte, 6), 1) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c03_avance_s40_pct' AS Codigo
        , ROUND(ROUND(AvancePct, 6), 1) AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c03_operaciones_s40' AS Codigo
        , Operaciones AS Valor
    FROM EnCurso
    UNION ALL
    SELECT
        'c04_desembolsos_set_2026' AS Codigo
        , ROUND(Monto, 1) AS Valor
    FROM MesCorte
    UNION ALL
    SELECT
        'c04_meta_set_2026' AS Codigo
        , ROUND(ROUND(Meta, 6), 1) AS Valor
    FROM MesCorte
    UNION ALL
    SELECT
        'c04_avance_set_2026_pct' AS Codigo
        , ROUND(ROUND(100 * Monto / Meta, 6), 1) AS Valor
    FROM MesCorte
    UNION ALL
    SELECT
        'c04_operaciones_set_2026' AS Codigo
        , Operaciones AS Valor
    FROM MesCorte
    UNION ALL
    SELECT
        'c05_avance_s39_' || LOWER(REPLACE(Zona, ' ', '_')) || '_pct' AS Codigo
        , ROUND(ROUND(100 * Monto / Meta, 6), 1) AS Valor
    FROM ZonaCerrada
    UNION ALL
    SELECT
        'c06_avance_s39_' || LOWER(REPLACE(NombreProducto, ' ', '_')) || '_pct' AS Codigo
        , ROUND(ROUND(100 * Monto / Meta, 6), 1) AS Valor
    FROM ProductoCerrada
    UNION ALL
    SELECT
        'c07_avance_s' || SemanaIso || '_pct' AS Codigo
        , ROUND(ROUND(AvancePct, 6), 1) AS Valor
    FROM Semana
    WHERE
        AnioIso = 2026
        AND SemanaIso BETWEEN 28 AND 40
    UNION ALL
    SELECT
        'c08_colocaciones_set_2026' AS Codigo
        , ROUND(Saldo, 2) AS Valor
    FROM Colocaciones
    UNION ALL
    SELECT
        'c08_meta_colocaciones_set_2026' AS Codigo
        , ROUND(Meta, 2) AS Valor
    FROM Colocaciones
    UNION ALL
    SELECT
        'c08_avance_colocaciones_pct' AS Codigo
        , ROUND(ROUND(100 * Saldo / Meta, 6), 1) AS Valor
    FROM Colocaciones
    UNION ALL
    SELECT
        'c08_avance_agencia_minimo_pct' AS Codigo
        , ROUND(ROUND(AvanceMinimoPct, 6), 1) AS Valor
    FROM Colocaciones
    UNION ALL
    SELECT
        'c08_avance_agencia_maximo_pct' AS Codigo
        , ROUND(ROUND(AvanceMaximoPct, 6), 1) AS Valor
    FROM Colocaciones
)

SELECT
    Codigo
    , CAST(Valor AS DECIMAL(38, 6)) AS Valor
FROM Cifra
