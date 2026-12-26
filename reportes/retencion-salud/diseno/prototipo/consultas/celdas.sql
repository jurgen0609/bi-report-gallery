-- Propósito : calcula los indicadores de retención de cada servicio y grupo, con sus totales, en cada cierre de mes.
-- Entradas  : persona, contrato y plaza, los datos limpios de datos/salud.
-- Salidas   : una fila por cierre (AAAAMM, de enero de 2024 a setiembre de 2026), servicio y grupo; IdServicio o
--             IdGrupo vacío es el total. Motivos, Tramos y Siguen son listas en texto: 7 motivos en su orden, 4
--             tramos de antigüedad y los que siguen a los 0 a 12 meses. Vencen son los contratos por vencer en 1 a
--             30, 31 a 60 y 61 a 90 días. El costo va en soles.
WITH Cierre AS (
    SELECT
        CAST(LAST_DAY(cal.Fecha) AS DATE) AS Fin
        , CAST(LAST_DAY(cal.Fecha - INTERVAL 12 MONTH) AS DATE) AS FinPrevio
        , CAST(LAST_DAY(cal.Fecha - INTERVAL 24 MONTH) AS DATE) AS FinAnteprevio
    FROM calendario AS cal
    WHERE
        cal.Fecha = cal.PrimerDiaMes
        AND cal.Fecha BETWEEN DATE '2024-01-01' AND DATE '2026-09-30'
)

-- Costo por salida de la sección 9 de la spec: 9,525 soles una enfermera y 4,044 un técnico.
, Salida AS (
    SELECT
        per.CodigoPersona
        , per.IdServicio
        , per.IdGrupo
        , per.FechaSalida
        , per.IdMotivo
        , CASE
            WHEN per.FechaSalida <= per.FechaIngreso + INTERVAL 3 MONTH THEN 1
            WHEN per.FechaSalida <= per.FechaIngreso + INTERVAL 12 MONTH THEN 2
            WHEN per.FechaSalida <= per.FechaIngreso + INTERVAL 36 MONTH THEN 3
            ELSE 4
        END AS Tramo
        , CASE per.IdGrupo WHEN 1 THEN 9525 ELSE 4044 END AS Costo
    FROM persona AS per
    WHERE per.FechaSalida IS NOT NULL
)

, Celda AS (
    SELECT
        cie.*
        , ser.IdServicio
        , grp.IdGrupo
    FROM Cierre AS cie
    CROSS JOIN servicio AS ser
    CROSS JOIN grupo AS grp
)

, SalidaPorCelda AS (
    SELECT
        cel.Fin
        , cel.IdServicio
        , cel.IdGrupo
        , COUNT(sal.CodigoPersona) AS Salidas
        , COALESCE(SUM(sal.Costo), 0) AS Costo
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 1) AS Motivo1
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 2) AS Motivo2
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 3) AS Motivo3
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 4) AS Motivo4
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 5) AS Motivo5
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 6) AS Motivo6
        , COUNT(*) FILTER (WHERE sal.IdMotivo = 7) AS Motivo7
        , COUNT(*) FILTER (WHERE sal.Tramo = 1) AS Tramo1
        , COUNT(*) FILTER (WHERE sal.Tramo = 2) AS Tramo2
        , COUNT(*) FILTER (WHERE sal.Tramo = 3) AS Tramo3
        , COUNT(*) FILTER (WHERE sal.Tramo = 4) AS Tramo4
    FROM Celda AS cel
    LEFT JOIN Salida AS sal
        ON
            cel.IdServicio = sal.IdServicio
            AND cel.IdGrupo = sal.IdGrupo
            AND cel.FinPrevio < sal.FechaSalida
            AND cel.Fin >= sal.FechaSalida
    GROUP BY ALL
)

-- La dotación es una foto de fin de mes: la ventana suma 12 fotos y la rotación usa su promedio.
, Foto AS (
    SELECT
        CAST(LAST_DAY(cal.Fecha) AS DATE) AS FinFoto
        , per.IdServicio
        , per.IdGrupo
        , COUNT(*) AS Dotacion
    FROM calendario AS cal
    INNER JOIN persona AS per
        ON
            LAST_DAY(cal.Fecha) >= per.FechaIngreso
            AND (per.FechaSalida IS NULL OR LAST_DAY(cal.Fecha) < per.FechaSalida)
    WHERE
        cal.Fecha = cal.PrimerDiaMes
        AND cal.Fecha BETWEEN DATE '2023-02-01' AND DATE '2026-09-30'
    GROUP BY ALL
)

, DotacionPorCelda AS (
    SELECT
        cel.Fin
        , cel.IdServicio
        , cel.IdGrupo
        , SUM(fot.Dotacion) AS SumaDotaciones
        , SUM(fot.Dotacion) FILTER (WHERE fot.FinFoto = cel.Fin) AS Dotacion
    FROM Celda AS cel
    INNER JOIN Foto AS fot
        ON
            cel.IdServicio = fot.IdServicio
            AND cel.IdGrupo = fot.IdGrupo
            AND cel.FinPrevio < fot.FinFoto
            AND cel.Fin >= fot.FinFoto
    GROUP BY ALL
)

, MesCumplido AS (
    SELECT UNNEST(GENERATE_SERIES(0, 12)) AS Numero
)

-- Solo ingresos que ya cumplieron 12 meses: los de la ventana que terminó un año antes del cierre.
, IngresoPorCelda AS (
    SELECT
        cel.Fin
        , cel.IdServicio
        , cel.IdGrupo
        , mes.Numero AS MesCumplido
        , COUNT(per.CodigoPersona) AS Ingresos
        , COUNT(per.CodigoPersona) FILTER (
            WHERE
            per.FechaSalida IS NULL
            OR per.FechaSalida > per.FechaIngreso + INTERVAL (mes.Numero) MONTH
        ) AS Siguen
    FROM Celda AS cel
    CROSS JOIN MesCumplido AS mes
    LEFT JOIN persona AS per
        ON
            cel.IdServicio = per.IdServicio
            AND cel.IdGrupo = per.IdGrupo
            AND cel.FinAnteprevio < per.FechaIngreso
            AND cel.FinPrevio >= per.FechaIngreso
    GROUP BY ALL
)

, PlazaPorCelda AS (
    SELECT
        cel.Fin
        , cel.IdServicio
        , cel.IdGrupo
        , COUNT(plz.IdPlaza) FILTER (
            WHERE
            plz.FechaApertura <= cel.Fin
            AND (plz.FechaCobertura IS NULL OR plz.FechaCobertura > cel.Fin)
        ) AS PlazasAbiertas
        , COUNT(plz.IdPlaza) FILTER (
            WHERE plz.FechaCobertura > cel.FinPrevio AND plz.FechaCobertura <= cel.Fin
        ) AS PlazasCubiertas
        , COALESCE(SUM(plz.FechaCobertura - plz.FechaApertura) FILTER (
            WHERE plz.FechaCobertura > cel.FinPrevio AND plz.FechaCobertura <= cel.Fin
        ), 0) AS DiasCobertura
    FROM Celda AS cel
    LEFT JOIN plaza AS plz
        ON
            cel.IdServicio = plz.IdServicio
            AND cel.IdGrupo = plz.IdGrupo
    GROUP BY ALL
)

-- Un contrato termina en su vencimiento o en la salida de la persona, lo que ocurra primero.
, ContratoPorCelda AS (
    SELECT
        cel.Fin
        , cel.IdServicio
        , cel.IdGrupo
        , COUNT(con.IdContrato) FILTER (WHERE con.FechaVencimiento - cel.Fin <= 30) AS Vencen30
        , COUNT(con.IdContrato) FILTER (WHERE con.FechaVencimiento - cel.Fin BETWEEN 31 AND 60) AS Vencen60
        , COUNT(con.IdContrato) FILTER (WHERE con.FechaVencimiento - cel.Fin BETWEEN 61 AND 90) AS Vencen90
    FROM Celda AS cel
    LEFT JOIN persona AS per
        ON
            cel.IdServicio = per.IdServicio
            AND cel.IdGrupo = per.IdGrupo
            AND cel.Fin >= per.FechaIngreso
            AND (per.FechaSalida IS NULL OR cel.Fin < per.FechaSalida)
    LEFT JOIN contrato AS con
        ON
            per.CodigoPersona = con.CodigoPersona
            AND cel.Fin >= con.FechaInicio
            AND cel.Fin < con.FechaVencimiento
            AND cel.Fin + 90 >= con.FechaVencimiento
    GROUP BY ALL
)

, SiguenPorNivel AS (
    SELECT
        Fin
        , IdServicio
        , IdGrupo
        , MesCumplido
        , SUM(Ingresos) AS Ingresos
        , SUM(Siguen) AS Siguen
    FROM IngresoPorCelda
    -- sqlfluff 4.5.0 pide un espacio entre CUBE y el paréntesis, y 4.4.0 lo rechaza.
    GROUP BY Fin, MesCumplido, CUBE(IdServicio, IdGrupo)  -- noqa: LT01
)

, Permanencia AS (
    SELECT
        Fin
        , IdServicio
        , IdGrupo
        , MAX(Ingresos) AS Ingresos
        , STRING_AGG(CAST(Siguen AS VARCHAR), ',' ORDER BY MesCumplido) AS Siguen
        , 100.0 * SUM(Siguen) FILTER (WHERE MesCumplido = 3) / NULLIF(MAX(Ingresos), 0) AS PermanenciaMes3
        , 100.0 * SUM(Siguen) FILTER (WHERE MesCumplido = 12) / NULLIF(MAX(Ingresos), 0) AS PermanenciaMes12
    FROM SiguenPorNivel
    GROUP BY Fin, IdServicio, IdGrupo
)

, Nivel AS (
    SELECT
        sal.Fin
        , sal.IdServicio
        , sal.IdGrupo
        , SUM(sal.Salidas) AS Salidas
        , SUM(sal.Costo) AS Costo
        , CONCAT_WS(
            ','
            , SUM(sal.Motivo1), SUM(sal.Motivo2), SUM(sal.Motivo3), SUM(sal.Motivo4)
            , SUM(sal.Motivo5), SUM(sal.Motivo6), SUM(sal.Motivo7)
        ) AS Motivos
        , CONCAT_WS(',', SUM(sal.Tramo1), SUM(sal.Tramo2), SUM(sal.Tramo3), SUM(sal.Tramo4)) AS Tramos
        , SUM(sal.Tramo1) + SUM(sal.Tramo2) AS SalidasPrimerAnio
        , SUM(dot.Dotacion) AS Dotacion
        , SUM(dot.SumaDotaciones) / 12 AS DotacionPromedio
        , 1200.0 * SUM(sal.Salidas) / SUM(dot.SumaDotaciones) AS Rotacion
        , SUM(plz.PlazasAbiertas) AS PlazasAbiertas
        , SUM(plz.PlazasCubiertas) AS PlazasCubiertas
        , 1.0 * SUM(plz.DiasCobertura) / NULLIF(SUM(plz.PlazasCubiertas), 0) AS DiasPromedio
        , CONCAT_WS(',', SUM(con.Vencen30), SUM(con.Vencen60), SUM(con.Vencen90)) AS Vencen
        , SUM(con.Vencen30) + SUM(con.Vencen60) + SUM(con.Vencen90) AS ContratosPorVencer
    FROM SalidaPorCelda AS sal
    INNER JOIN DotacionPorCelda AS dot
        ON
            sal.Fin = dot.Fin
            AND sal.IdServicio = dot.IdServicio
            AND sal.IdGrupo = dot.IdGrupo
    INNER JOIN PlazaPorCelda AS plz
        ON
            sal.Fin = plz.Fin
            AND sal.IdServicio = plz.IdServicio
            AND sal.IdGrupo = plz.IdGrupo
    INNER JOIN ContratoPorCelda AS con
        ON
            sal.Fin = con.Fin
            AND sal.IdServicio = con.IdServicio
            AND sal.IdGrupo = con.IdGrupo
    -- sqlfluff 4.5.0 pide un espacio entre CUBE y el paréntesis, y 4.4.0 lo rechaza.
    GROUP BY sal.Fin, CUBE(sal.IdServicio, sal.IdGrupo)  -- noqa: LT01
)

SELECT
    CAST(STRFTIME(niv.Fin, '%Y%m') AS INTEGER) AS Cierre
    , niv.IdServicio
    , niv.IdGrupo
    , CAST(niv.Salidas AS INTEGER) AS Salidas
    , CAST(niv.Costo AS INTEGER) AS Costo
    , niv.Motivos
    , niv.Tramos
    , CAST(niv.SalidasPrimerAnio AS INTEGER) AS SalidasPrimerAnio
    , CAST(niv.Dotacion AS INTEGER) AS Dotacion
    , niv.DotacionPromedio
    , niv.Rotacion
    , CAST(per.Ingresos AS INTEGER) AS Ingresos
    , per.Siguen
    , per.PermanenciaMes3
    , per.PermanenciaMes12
    , CAST(niv.PlazasAbiertas AS INTEGER) AS PlazasAbiertas
    , CAST(niv.PlazasCubiertas AS INTEGER) AS PlazasCubiertas
    , niv.DiasPromedio
    , niv.Vencen
    , CAST(niv.ContratosPorVencer AS INTEGER) AS ContratosPorVencer
FROM Nivel AS niv
INNER JOIN Permanencia AS per
    ON
        niv.Fin = per.Fin
        AND niv.IdServicio IS NOT DISTINCT FROM per.IdServicio
        AND niv.IdGrupo IS NOT DISTINCT FROM per.IdGrupo
ORDER BY
    Cierre
    , niv.IdServicio NULLS FIRST
    , niv.IdGrupo NULLS FIRST
