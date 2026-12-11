-- Propósito : cifra C11, las identidades del embudo por cohorte de mes de ingreso y producto.
-- Entradas  : banca_hecho_solicitud.
-- Salidas   : una fila por cohorte que no cumple; sin filas, la prueba pasa.
WITH Cohorte AS (
    SELECT
        IdProducto
        , IdFechaIngreso // 100 AS Mes
        , COUNT(*) AS Ingresadas
        , COUNT(IdFechaDecision) AS Decididas
        , COUNT(*) FILTER (WHERE Estado = 'Desistida en evaluación') AS Desistidas
        , COUNT(*) FILTER (WHERE Estado = 'En evaluación al corte') AS EnEvaluacion
        , COUNT(*) FILTER (WHERE Estado = 'Rechazada') AS Rechazadas
        , COUNT(*) FILTER (WHERE Estado = 'Desembolsada') AS Desembolsadas
        , COUNT(*) FILTER (WHERE Estado = 'Aprobada sin desembolso') AS SinDesembolso
        , COUNT(*) FILTER (WHERE Estado = 'Aprobada por desembolsar al corte') AS PorDesembolsar
    FROM {{ ref('banca_hecho_solicitud') }}
    GROUP BY Mes, IdProducto
)

SELECT
    Mes
    , IdProducto
    , Ingresadas
    , Decididas
FROM Cohorte
WHERE
    Ingresadas <> Decididas + Desistidas + EnEvaluacion
    OR Decididas <> Desembolsadas + SinDesembolso + PorDesembolsar + Rechazadas
