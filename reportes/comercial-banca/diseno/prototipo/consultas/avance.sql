-- Propósito : calcula el avance de desembolsos contra la meta de cada semana del chip Semana, para la red,
--             cada zona, cada producto y cada zona por producto.
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, agencias, productos, rubros, plan y
--             desembolsos).
-- Salidas   : una fila por semana, zona y producto; Zona o Producto en NULL es el total. Montos en millones
--             de soles. La meta es la del mes repartida por sus días hábiles (spec, sección 6); la semana en
--             curso lleva su meta a la fecha y su año anterior en los mismos días. Las semanas de 2025 van
--             sin meta y la S01 de 2026 sin año anterior (D9 y D19).
WITH Dia AS (
    SELECT
        Fecha
        , EsDiaHabil
        , IdFecha // 100 AS Mes
        , COUNT(*) FILTER (WHERE EsDiaHabil) OVER (PARTITION BY IdFecha // 100) AS HabilesMes
    FROM banca_dim_fecha
)

, Calendario AS (
    SELECT
        ISOYEAR(Fecha) AS AnioIso
        , WEEKOFYEAR(Fecha) AS SemanaIso
        , MIN(Fecha) AS Inicio
        , MAX(Fecha) AS Fin
        , MAX(Fecha) FILTER (WHERE EsDiaHabil AND Fecha <= DATE '2026-09-30') AS UltimoHabil
    FROM banca_dim_fecha
    GROUP BY ALL
)

-- El corte recorta la semana en curso; el año anterior toma los mismos días de su semana. El mes a la
-- fecha es el del último día hábil de la semana, hasta ese día.
, Semana AS (
    SELECT
        act.Inicio
        , act.Fin
        , act.UltimoHabil AS FinMes
        , ant.Inicio AS InicioPy
        , act.AnioIso || '-S' || LPAD(CAST(act.SemanaIso AS VARCHAR), 2, '0') AS Clave
        , LEAST(act.Fin, DATE '2026-09-30') AS Corte
        , DATE_TRUNC('month', act.UltimoHabil) AS InicioMes
        , act.AnioIso = 2026 AS ConMeta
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

, MetaDia AS (
    SELECT
        dia.Fecha
        , pln.IdAgencia
        , pln.IdProducto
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
        , des.IdProducto
        , des.Monto
    FROM banca_hecho_desembolso AS des
    INNER JOIN banca_dim_fecha AS fch
        ON des.IdFecha = fch.IdFecha
)

-- Cada medida en su propia columna y las demás en cero, para sumarlas en un solo paso.
, Movimiento AS (
    SELECT
        sem.Clave
        , rea.IdAgencia
        , rea.IdProducto
        , rea.Monto
        , 1 AS Operaciones
        , 0 AS Meta
        , 0 AS MetaCorte
        , 0 AS MontoPy
        , 0 AS OperacionesPy
        , 0 AS MontoMes
        , 0 AS OperacionesMes
        , 0 AS MetaMes
    FROM RealDia AS rea
    INNER JOIN Semana AS sem
        ON rea.Fecha BETWEEN sem.Inicio AND sem.Corte
    UNION ALL
    SELECT
        sem.Clave
        , met.IdAgencia
        , met.IdProducto
        , 0 AS Monto
        , 0 AS Operaciones
        , met.Meta
        , IF(met.Fecha <= sem.Corte, met.Meta, 0) AS MetaCorte
        , 0 AS MontoPy
        , 0 AS OperacionesPy
        , 0 AS MontoMes
        , 0 AS OperacionesMes
        , 0 AS MetaMes
    FROM MetaDia AS met
    INNER JOIN Semana AS sem
        ON met.Fecha BETWEEN sem.Inicio AND sem.Fin
    WHERE sem.ConMeta
    UNION ALL
    SELECT
        sem.Clave
        , rea.IdAgencia
        , rea.IdProducto
        , 0 AS Monto
        , 0 AS Operaciones
        , 0 AS Meta
        , 0 AS MetaCorte
        , rea.Monto AS MontoPy
        , 1 AS OperacionesPy
        , 0 AS MontoMes
        , 0 AS OperacionesMes
        , 0 AS MetaMes
    FROM RealDia AS rea
    INNER JOIN Semana AS sem
        ON rea.Fecha BETWEEN sem.InicioPy AND sem.CortePy
    WHERE sem.ConPy
    UNION ALL
    SELECT
        sem.Clave
        , rea.IdAgencia
        , rea.IdProducto
        , 0 AS Monto
        , 0 AS Operaciones
        , 0 AS Meta
        , 0 AS MetaCorte
        , 0 AS MontoPy
        , 0 AS OperacionesPy
        , rea.Monto AS MontoMes
        , 1 AS OperacionesMes
        , 0 AS MetaMes
    FROM RealDia AS rea
    INNER JOIN Semana AS sem
        ON rea.Fecha BETWEEN sem.InicioMes AND sem.FinMes
    UNION ALL
    SELECT
        sem.Clave
        , met.IdAgencia
        , met.IdProducto
        , 0 AS Monto
        , 0 AS Operaciones
        , 0 AS Meta
        , 0 AS MetaCorte
        , 0 AS MontoPy
        , 0 AS OperacionesPy
        , 0 AS MontoMes
        , 0 AS OperacionesMes
        , met.Meta AS MetaMes
    FROM MetaDia AS met
    INNER JOIN Semana AS sem
        ON met.Fecha BETWEEN sem.InicioMes AND sem.FinMes
    WHERE sem.ConMeta
)

-- «Sin producto» no tiene meta de desembolsos.
, Base AS (
    SELECT
        mov.Clave
        , age.Zona
        , prd.NombreProducto AS Producto
        , SUM(mov.Monto) AS Monto
        , SUM(mov.Operaciones) AS Operaciones
        , SUM(mov.Meta) AS Meta
        , SUM(mov.MetaCorte) AS MetaCorte
        , SUM(mov.MontoPy) AS MontoPy
        , SUM(mov.OperacionesPy) AS OperacionesPy
        , SUM(mov.MontoMes) AS MontoMes
        , SUM(mov.OperacionesMes) AS OperacionesMes
        , SUM(mov.MetaMes) AS MetaMes
    FROM Movimiento AS mov
    INNER JOIN banca_dim_agencia AS age
        ON mov.IdAgencia = age.IdAgencia
    INNER JOIN banca_dim_producto AS prd
        ON mov.IdProducto = prd.IdProducto
    WHERE prd.NombreProducto <> 'Sin producto'
    GROUP BY ALL
)

-- Los cuatro niveles de total: la red, la zona, el producto y la zona por producto.
, Nivel AS (
    SELECT
        val.PorZona
        , val.PorProducto
    FROM (VALUES (FALSE, FALSE), (TRUE, FALSE), (FALSE, TRUE), (TRUE, TRUE)) AS val (PorZona, PorProducto)
)

-- La sede central suma en la red y en el producto, pero no es una zona del ranking.
, Agregado AS (
    SELECT
        bas.Clave
        , IF(niv.PorZona, bas.Zona, NULL) AS Zona
        , IF(niv.PorProducto, bas.Producto, NULL) AS Producto
        , SUM(bas.Monto) AS Monto
        , SUM(bas.Operaciones) AS Operaciones
        , SUM(bas.Meta) AS Meta
        , SUM(bas.MetaCorte) AS MetaCorte
        , SUM(bas.MontoPy) AS MontoPy
        , SUM(bas.OperacionesPy) AS OperacionesPy
        , SUM(bas.MontoMes) AS MontoMes
        , SUM(bas.OperacionesMes) AS OperacionesMes
        , SUM(bas.MetaMes) AS MetaMes
    FROM Base AS bas
    CROSS JOIN Nivel AS niv
    WHERE NOT niv.PorZona OR bas.Zona <> 'Sede central'
    GROUP BY ALL
)

SELECT
    agr.Clave
    , agr.Zona
    , agr.Producto
    , agr.Monto
    , agr.Operaciones
    , agr.MontoMes
    , agr.OperacionesMes
    , IF(sem.ConMeta, agr.Meta, NULL) AS Meta
    , IF(sem.ConMeta, agr.MetaCorte, NULL) AS MetaCorte
    , IF(sem.ConMeta, 100 * agr.Monto / agr.MetaCorte, NULL) AS AvancePct
    , IF(sem.ConPy, agr.MontoPy, NULL) AS MontoPy
    , IF(sem.ConPy, agr.OperacionesPy, NULL) AS OperacionesPy
    , IF(sem.ConPy, 100 * agr.Monto / agr.MontoPy - 100, NULL) AS VariacionPyPct
    , IF(sem.ConMeta, agr.MetaMes, NULL) AS MetaMes
    , IF(sem.ConMeta, 100 * agr.MontoMes / agr.MetaMes, NULL) AS AvanceMesPct
FROM Agregado AS agr
INNER JOIN Semana AS sem
    ON agr.Clave = sem.Clave
ORDER BY agr.Clave, agr.Zona NULLS FIRST, agr.Producto NULLS FIRST
