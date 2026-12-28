-- Propósito : suma los desembolsos de cada ejecutivo en las 4 semanas cerradas hasta la S39 de 2026, para
--             compararlo con la mediana de sus pares en la página 2 (P4, D6 y D15).
-- Entradas  : las vistas de banca de galeria.duckdb (fechas, agencias, ejecutivos, carteras y desembolsos).
-- Salidas   : una fila por ejecutivo, con su agencia, zona y cartera, el monto en millones de soles, las
--             operaciones y el ticket en miles. El ejecutivo sin operaciones en la ventana cuenta con cero.
--             La ventana de S36 a S39 vale para la S39 y para la S40 en curso, que aún no cierra.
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

SELECT
    eje.CodigoEjecutivo
    , age.CodigoAgencia
    , age.Zona
    , car.Cartera
    , COALESCE(des.Monto, 0) AS Monto
    , COALESCE(des.Operaciones, 0) AS Operaciones
    , 1000 * des.Monto / des.Operaciones AS TicketMiles
FROM banca_dim_ejecutivo AS eje
INNER JOIN banca_dim_agencia AS age
    ON eje.IdAgencia = age.IdAgencia
INNER JOIN banca_dim_cartera_ejecutivo AS car
    ON eje.IdEjecutivo = car.IdEjecutivo
LEFT JOIN Desembolso AS des
    ON eje.IdEjecutivo = des.IdEjecutivo
ORDER BY age.CodigoAgencia, eje.CodigoEjecutivo
