-- Propósito : calcula la mediana de los pares de cada ejecutivo: los de su misma zona y cartera (D6), en las
--             4 semanas cerradas hasta la S39 de 2026 (D15).
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, agencias, ejecutivos, carteras y desembolsos).
-- Salidas   : una fila por zona y cartera, con el número de ejecutivos y la mediana de su monto, en
--             millones de soles, y de sus operaciones. El ejecutivo sin operaciones entra con cero.
WITH Ventana AS (
    SELECT IdFecha
    FROM banca_dim_fecha
    WHERE ISOYEAR(Fecha) = 2026 AND WEEKOFYEAR(Fecha) BETWEEN 36 AND 39
)

, Desembolso AS (
    SELECT
        des.IdEjecutivo
        , SUM(des.Monto) AS Monto
        , COUNT(*) AS Operaciones
    FROM banca_hecho_desembolso AS des
    INNER JOIN Ventana AS ven
        ON des.IdFecha = ven.IdFecha
    GROUP BY ALL
)

, Ejecutivo AS (
    SELECT
        age.Zona
        , car.Cartera
        , COALESCE(des.Monto, 0) AS Monto
        , COALESCE(des.Operaciones, 0) AS Operaciones
    FROM banca_dim_ejecutivo AS eje
    INNER JOIN banca_dim_agencia AS age
        ON eje.IdAgencia = age.IdAgencia
    INNER JOIN banca_dim_cartera_ejecutivo AS car
        ON eje.IdEjecutivo = car.IdEjecutivo
    LEFT JOIN Desembolso AS des
        ON eje.IdEjecutivo = des.IdEjecutivo
)

SELECT
    Zona
    , Cartera
    , COUNT(*) AS Ejecutivos
    , MEDIAN(Monto) AS MedianaMonto
    , MEDIAN(Operaciones) AS MedianaOperaciones
FROM Ejecutivo
GROUP BY ALL
ORDER BY Zona, Cartera
