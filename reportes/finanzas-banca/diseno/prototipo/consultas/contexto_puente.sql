-- Propósito : calcula el contexto que acompaña a las palancas de volumen, gastos y otros del puente.
-- Entradas  : las vistas de banca de galeria.duckdb (hechos de resultado, plan y cartera, y rubros).
-- Salidas   : una fila por concepto, con Ejecutado y Plan de enero a setiembre de 2026 en millones de
--             soles; los saldos son el promedio simple de los fines de mes y el de setiembre.
WITH Movimiento AS (
    SELECT
        'Real' AS Escenario
        , rub.CodigoRubro
        , res.Monto
    FROM banca_hecho_resultado AS res
    INNER JOIN banca_dim_rubro AS rub
        ON res.IdRubro = rub.IdRubro
    WHERE res.IdFecha BETWEEN 20260101 AND 20260901
    UNION ALL
    SELECT
        'Plan' AS Escenario
        , rub.CodigoRubro
        , pln.Monto
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND pln.IdFecha BETWEEN 20260101 AND 20260901
)

, Concepto AS (
    SELECT
        Escenario
        , -SUM(Monto) FILTER (
            WHERE CodigoRubro IN ('gastos_personal', 'gastos_generales', 'depreciacion')
        ) AS GastoOperativo
        , SUM(Monto) FILTER (
            WHERE CodigoRubro IN ('ingresos_financieros', 'gastos_financieros', 'ingresos_servicios')
        ) AS IngresoOperativo
        , SUM(Monto) FILTER (WHERE CodigoRubro = 'ingresos_servicios') AS Servicios
        , SUM(Monto) FILTER (WHERE CodigoRubro = 'otros_ingresos_gastos') AS OtrosIngresos
        , SUM(Monto) FILTER (WHERE CodigoRubro = 'impuesto_renta') AS Impuesto
    FROM Movimiento
    GROUP BY Escenario
)

, Saldo AS (
    SELECT
        SUM(Saldo) / COUNT(DISTINCT IdFecha) AS Promedio
        , SUM(Saldo) FILTER (WHERE IdFecha = 20260901) AS Cierre
    FROM banca_hecho_cartera
    WHERE IdFecha BETWEEN 20260101 AND 20260901
)

, SaldoPlan AS (
    SELECT
        SUM(pln.Monto) / COUNT(DISTINCT pln.IdFecha) AS Promedio
        , SUM(pln.Monto) FILTER (WHERE pln.IdFecha = 20260901) AS Cierre
    FROM banca_hecho_plan AS pln
    INNER JOIN banca_dim_rubro AS rub
        ON pln.IdRubro = rub.IdRubro
    WHERE
        pln.IdEscenario = 2
        AND rub.CodigoRubro = 'meta_saldo_colocaciones'
        AND pln.IdFecha BETWEEN 20260101 AND 20260901
)

, Ancho AS (
    SELECT
        MAX(GastoOperativo) FILTER (WHERE Escenario = 'Real') AS GastoReal
        , MAX(GastoOperativo) FILTER (WHERE Escenario = 'Plan') AS GastoPlan
        , MAX(IngresoOperativo) FILTER (WHERE Escenario = 'Real') AS IngresoReal
        , MAX(IngresoOperativo) FILTER (WHERE Escenario = 'Plan') AS IngresoPlan
        , MAX(Servicios) FILTER (WHERE Escenario = 'Real') AS ServiciosReal
        , MAX(Servicios) FILTER (WHERE Escenario = 'Plan') AS ServiciosPlan
        , MAX(OtrosIngresos) FILTER (WHERE Escenario = 'Real') AS OtrosReal
        , MAX(OtrosIngresos) FILTER (WHERE Escenario = 'Plan') AS OtrosPlan
        , MAX(Impuesto) FILTER (WHERE Escenario = 'Real') AS ImpuestoReal
        , MAX(Impuesto) FILTER (WHERE Escenario = 'Plan') AS ImpuestoPlan
    FROM Concepto
)

SELECT
    'gasto_operativo' AS Concepto
    , anc.GastoReal AS Ejecutado
    , anc.GastoPlan AS Plan
FROM Ancho AS anc
UNION ALL
SELECT
    'ingreso_operativo' AS Concepto
    , anc.IngresoReal AS Ejecutado
    , anc.IngresoPlan AS Plan
FROM Ancho AS anc
UNION ALL
SELECT
    'servicios' AS Concepto
    , anc.ServiciosReal AS Ejecutado
    , anc.ServiciosPlan AS Plan
FROM Ancho AS anc
UNION ALL
SELECT
    'otros_ingresos_gastos' AS Concepto
    , anc.OtrosReal AS Ejecutado
    , anc.OtrosPlan AS Plan
FROM Ancho AS anc
UNION ALL
SELECT
    'impuesto' AS Concepto
    , anc.ImpuestoReal AS Ejecutado
    , anc.ImpuestoPlan AS Plan
FROM Ancho AS anc
UNION ALL
SELECT
    'saldo_promedio' AS Concepto
    , sld.Promedio AS Ejecutado
    , spl.Promedio AS Plan
FROM Saldo AS sld
CROSS JOIN SaldoPlan AS spl
UNION ALL
SELECT
    'saldo_cierre' AS Concepto
    , sld.Cierre AS Ejecutado
    , spl.Cierre AS Plan
FROM Saldo AS sld
CROSS JOIN SaldoPlan AS spl
