-- Propósito : el forecast no se aleja del plan y la línea de cierre del resultado es pequeña.
-- Entradas  : los hechos de plan y resultado y la dimensión de rubros.
-- Salidas   : una fila por rubro o bloque fuera de límite; sin filas, la prueba pasa.
-- Límites: razón real sobre plan entre 0,5 y 1,5; «otros ingresos y gastos» hasta el 10 % del margen bruto.
WITH Movimiento AS (
    SELECT
        IdFecha
        , 1 AS IdEscenario
        , IdRubro
        , Monto
    FROM {{ ref('banca_hecho_resultado') }}
    UNION ALL
    SELECT
        IdFecha
        , IdEscenario
        , IdRubro
        , Monto
    FROM {{ ref('banca_hecho_plan') }}
)

, Detalle AS (
    SELECT
        mov.IdFecha
        , mov.IdEscenario
        , rub.CodigoRubro
        , rub.EsSaldo
        , mov.Monto
    FROM Movimiento AS mov
    INNER JOIN {{ ref('banca_dim_rubro') }} AS rub
        ON mov.IdRubro = rub.IdRubro
)

-- La razón del forecast: acumulada de enero a setiembre en los flujos y la del corte en los saldos.
, Razon AS (
    SELECT
        CodigoRubro
        , SUM(Monto) FILTER (WHERE IdEscenario = 3) / SUM(Monto) FILTER (WHERE IdEscenario = 2) AS Razon
    FROM Detalle
    WHERE
        CodigoRubro <> 'otros_ingresos_gastos'
        AND IdFecha BETWEEN 20260101 AND 20260901
        AND (NOT EsSaldo OR IdFecha = 20260901)
    GROUP BY CodigoRubro
)

, Bloque (Bloque, IdEscenario, Desde, Hasta) AS (
    VALUES
    ('ac_ene_set_2025', 1, 20250101, 20250901)
    , ('ac_oct_dic_2025', 1, 20251001, 20251201)
    , ('ac_ene_set_2026', 1, 20260101, 20260901)
    , ('pl_2025', 2, 20250101, 20251201)
    , ('pl_ene_set_2026', 2, 20260101, 20260901)
    , ('pl_oct_dic_2026', 2, 20261001, 20261201)
    , ('fc_oct_dic_2026', 3, 20261001, 20261201)
)

, Cierre AS (
    SELECT
        blq.Bloque
        , ABS(SUM(det.Monto) FILTER (WHERE det.CodigoRubro = 'otros_ingresos_gastos'))
        / SUM(det.Monto) FILTER (
            WHERE det.CodigoRubro IN ('ingresos_financieros', 'gastos_financieros')
        ) AS Razon
    FROM Bloque AS blq
    INNER JOIN Detalle AS det
        ON
            blq.IdEscenario = det.IdEscenario
            AND det.IdFecha BETWEEN blq.Desde AND blq.Hasta
    GROUP BY blq.Bloque
)

SELECT
    CodigoRubro AS Concepto
    , Razon
FROM Razon
WHERE
    Razon IS NULL
    OR Razon NOT BETWEEN 0.5 AND 1.5
UNION ALL
SELECT
    Bloque AS Concepto
    , Razon
FROM Cierre
WHERE
    Razon IS NULL
    OR Razon > 0.1
