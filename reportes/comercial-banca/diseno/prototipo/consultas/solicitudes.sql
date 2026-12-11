-- Propósito : resume el embudo de la cohorte de ingreso de cada semana del chip Semana (K3 a K6), para la
--             red, cada zona, cada producto y cada zona por producto.
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, agencias, productos y el agregado diario de
--             solicitudes).
-- Salidas   : una fila por semana, zona y producto; Zona o Producto en NULL es el total. La cohorte es la
--             de ingreso (D11) y cada estado es el del corte (D12). La semana en curso compara con los
--             mismos días de su semana del año anterior; la S01 de 2026 y las semanas de 2025 van sin año
--             anterior (D19).
WITH Calendario AS (
    SELECT
        ISOYEAR(Fecha) AS AnioIso
        , WEEKOFYEAR(Fecha) AS SemanaIso
        , MIN(Fecha) AS Inicio
        , MAX(Fecha) AS Fin
    FROM banca_dim_fecha
    GROUP BY ALL
)

, Semana AS (
    SELECT
        act.Inicio
        , ant.Inicio AS InicioPy
        , act.AnioIso || '-S' || LPAD(CAST(act.SemanaIso AS VARCHAR), 2, '0') AS Clave
        , LEAST(act.Fin, DATE '2026-09-30') AS Corte
        , act.AnioIso = 2026 AND act.SemanaIso > 1 AS ConPy
        , ant.Inicio + CAST(DATE_DIFF('day', act.Inicio, LEAST(act.Fin, DATE '2026-09-30')) AS INTEGER) AS CortePy
    FROM Calendario AS act
    LEFT JOIN Calendario AS ant
        ON
            act.AnioIso - 1 = ant.AnioIso
            AND act.SemanaIso = ant.SemanaIso
    WHERE
        (act.AnioIso = 2026 AND (act.SemanaIso = 1 OR act.SemanaIso BETWEEN 28 AND 40))
        OR (act.AnioIso = 2025 AND act.SemanaIso = 39)
)

-- Cada semana con su ventana del año anterior, marcada para separarlas al final.
, Ventana AS (
    SELECT
        Clave
        , Inicio
        , Corte AS Fin
        , FALSE AS EsPy
    FROM Semana
    UNION ALL
    SELECT
        Clave
        , InicioPy AS Inicio
        , CortePy AS Fin
        , TRUE AS EsPy
    FROM Semana
    WHERE ConPy
)

-- Decididas son las aprobadas y las rechazadas; las desistidas y las que siguen en evaluación no entran
-- (K4, D17). Conversión se mide sobre las aprobadas con acción final: desembolsadas y sin desembolso (K5).
, Base AS (
    SELECT
        ven.Clave
        , ven.EsPy
        , age.Zona
        , prd.NombreProducto AS Producto
        , SUM(sol.NumeroSolicitudes) AS Ingresadas
        , COALESCE(SUM(sol.NumeroSolicitudes) FILTER (
            WHERE sol.Estado IN (
                'Desembolsada', 'Aprobada sin desembolso', 'Aprobada por desembolsar al corte', 'Rechazada'
            )
        ), 0) AS Decididas
        , COALESCE(SUM(sol.NumeroSolicitudes) FILTER (
            WHERE sol.Estado IN ('Desembolsada', 'Aprobada sin desembolso', 'Aprobada por desembolsar al corte')
        ), 0) AS Aprobadas
        , COALESCE(SUM(sol.NumeroSolicitudes) FILTER (WHERE sol.Estado = 'Desembolsada'), 0) AS Desembolsadas
        , COALESCE(SUM(sol.NumeroSolicitudes) FILTER (WHERE sol.Estado = 'Aprobada sin desembolso'), 0)
            AS SinDesembolso
        , COALESCE(SUM(sol.DiasRespuestaTotal), 0) AS DiasRespuesta
        , COALESCE(SUM(sol.DecididasEnEstandar), 0) AS EnEstandar
    FROM banca_hecho_solicitud_dia AS sol
    INNER JOIN banca_dim_fecha AS fch
        ON sol.IdFecha = fch.IdFecha
    INNER JOIN Ventana AS ven
        ON fch.Fecha BETWEEN ven.Inicio AND ven.Fin
    INNER JOIN banca_dim_agencia AS age
        ON sol.IdAgencia = age.IdAgencia
    INNER JOIN banca_dim_producto AS prd
        ON sol.IdProducto = prd.IdProducto
    GROUP BY ALL
)

-- Los cuatro niveles de total: la red, la zona, el producto y la zona por producto.
, Nivel AS (
    SELECT
        val.PorZona
        , val.PorProducto
    FROM (VALUES (FALSE, FALSE), (TRUE, FALSE), (FALSE, TRUE), (TRUE, TRUE)) AS val (PorZona, PorProducto)
)

, Agregado AS (
    SELECT
        bas.Clave
        , bas.EsPy
        , IF(niv.PorZona, bas.Zona, NULL) AS Zona
        , IF(niv.PorProducto, bas.Producto, NULL) AS Producto
        , SUM(bas.Ingresadas) AS Ingresadas
        , SUM(bas.Decididas) AS Decididas
        , SUM(bas.Aprobadas) AS Aprobadas
        , SUM(bas.Desembolsadas) AS Desembolsadas
        , SUM(bas.SinDesembolso) AS SinDesembolso
        , SUM(bas.DiasRespuesta) AS DiasRespuesta
        , SUM(bas.EnEstandar) AS EnEstandar
    FROM Base AS bas
    CROSS JOIN Nivel AS niv
    GROUP BY ALL
)

SELECT
    act.Clave
    , act.Zona
    , act.Producto
    , act.Ingresadas
    , act.Decididas
    , act.Aprobadas
    , act.Desembolsadas
    , act.SinDesembolso
    , ant.Ingresadas AS IngresadasPy
    , 100 * act.Aprobadas / NULLIF(act.Decididas, 0) AS AprobacionPct
    , 100 * act.Desembolsadas / NULLIF(act.Desembolsadas + act.SinDesembolso, 0) AS ConversionPct
    , act.DiasRespuesta / NULLIF(act.Decididas, 0) AS RespuestaDias
    , 100 * act.EnEstandar / NULLIF(act.Decididas, 0) AS EnEstandarPct
    , 100 * act.Ingresadas / NULLIF(ant.Ingresadas, 0) - 100 AS VariacionIngresadasPyPct
    , 100 * ant.Aprobadas / NULLIF(ant.Decididas, 0) AS AprobacionPyPct
    , 100 * ant.Desembolsadas / NULLIF(ant.Desembolsadas + ant.SinDesembolso, 0) AS ConversionPyPct
    , ant.DiasRespuesta / NULLIF(ant.Decididas, 0) AS RespuestaPyDias
    , 100 * ant.EnEstandar / NULLIF(ant.Decididas, 0) AS EnEstandarPyPct
FROM Agregado AS act
LEFT JOIN Agregado AS ant
    ON
        act.Clave = ant.Clave
        AND act.Zona IS NOT DISTINCT FROM ant.Zona
        AND act.Producto IS NOT DISTINCT FROM ant.Producto
        AND ant.EsPy
WHERE NOT act.EsPy
ORDER BY act.Clave, act.Zona NULLS FIRST, act.Producto NULLS FIRST
