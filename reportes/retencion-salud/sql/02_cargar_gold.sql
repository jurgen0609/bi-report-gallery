-- Propósito : reconstruye gold desde silver y frena la publicación si no concilia (R9 y R10).
-- Entradas  : lh_retencion.silver.*, @FechaApertura (foto inicial) y @FechaCorte (último cierre).
-- Salidas   : las tablas gold.*, con el grano de la sección 7 de la spec, y gold.aviso_calidad.
-- Ejecución : EXEC gold.CargarGold @FechaCorte = '20260930'; reejecutable, en una transacción.
CREATE OR ALTER PROCEDURE gold.CargarGold
    @FechaCorte DATE
    , @FechaApertura DATE = '20211231'
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    DECLARE @Mensaje VARCHAR(400);

    BEGIN TRY
        BEGIN TRANSACTION;

        DELETE FROM gold.dim_fecha;
        WITH Digitos AS (
            SELECT dig.Numero
            FROM (VALUES (0), (1), (2), (3), (4), (5), (6), (7), (8), (9)) AS dig(Numero)
        )

        , Dias AS (
            SELECT
                DATEADD(
                    DAY
                    , mil.Numero * 1000 + cen.Numero * 100 + dec.Numero * 10 + uni.Numero
                    , CAST('20100101' AS DATE)
                ) AS Fecha
            FROM Digitos AS mil
            CROSS JOIN Digitos AS cen
            CROSS JOIN Digitos AS dec
            CROSS JOIN Digitos AS uni
        )

        INSERT INTO gold.dim_fecha (
            IdFecha, Fecha, Anio, NumeroMes, NombreMes, NumeroDiaSemana, NombreDia, PrimerDiaMes
        )
        SELECT
            YEAR(dia.Fecha) * 10000 + MONTH(dia.Fecha) * 100 + DAY(dia.Fecha) AS IdFecha
            , dia.Fecha
            , YEAR(dia.Fecha) AS Anio
            , MONTH(dia.Fecha) AS NumeroMes
            , CHOOSE(
                MONTH(dia.Fecha)
                , 'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio'
                , 'Julio', 'Agosto', 'Setiembre', 'Octubre', 'Noviembre', 'Diciembre'
            ) AS NombreMes
            -- El 1 de enero de 1900 fue lunes: el resto da el día ISO sin depender del idioma.
            , DATEDIFF(DAY, '19000101', dia.Fecha) % 7 + 1 AS NumeroDiaSemana
            , CHOOSE(
                DATEDIFF(DAY, '19000101', dia.Fecha) % 7 + 1
                , 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'
            ) AS NombreDia
            , DATEFROMPARTS(YEAR(dia.Fecha), MONTH(dia.Fecha), 1) AS PrimerDiaMes
        FROM Dias AS dia
        WHERE dia.Fecha <= '20271231';

        DELETE FROM gold.dim_servicio;
        INSERT INTO gold.dim_servicio (IdServicio, NombreServicio)
        SELECT
            srv.IdServicio
            , srv.NombreServicio
        FROM lh_retencion.silver.servicio AS srv;

        -- Costo por salida de la sección 9 de la spec: selección, sobretiempo e inducción.
        DELETE FROM gold.dim_grupo;
        INSERT INTO gold.dim_grupo (
            IdGrupo, NombreGrupo, CostoSeleccion, CostoSobretiempo, CostoInduccion
        )
        SELECT
            gru.IdGrupo
            , gru.NombreGrupo
            , cos.CostoSeleccion
            , cos.CostoSobretiempo
            , cos.CostoInduccion
        FROM lh_retencion.silver.grupo AS gru
        INNER JOIN (
            VALUES ('Enfermeras', 2000, 2205, 5320), ('Técnicos', 1200, 1260, 1584)
        ) AS cos(NombreGrupo, CostoSeleccion, CostoSobretiempo, CostoInduccion)
            ON gru.NombreGrupo = cos.NombreGrupo;

        DELETE FROM gold.dim_persona;
        INSERT INTO gold.dim_persona (CodigoPersona, FechaIngreso)
        SELECT
            per.CodigoPersona
            , per.FechaIngreso
        FROM lh_retencion.silver.persona AS per
        WHERE per.FechaIngreso <= @FechaCorte;

        DELETE FROM gold.dim_antiguedad;
        INSERT INTO gold.dim_antiguedad (IdAntiguedad, NombreAntiguedad)
        VALUES (1, 'Hasta 3 meses'), (2, '3 a 12 meses'), (3, '1 a 3 años'), (4, 'Más de 3 años');

        DELETE FROM gold.dim_motivo;
        INSERT INTO gold.dim_motivo (IdMotivo, NombreMotivo, Responsable, DaAccion)
        SELECT
            mot.IdMotivo
            , mot.NombreMotivo
            , mot.Responsable
            , mot.DaAccion
        FROM lh_retencion.silver.motivo AS mot;

        INSERT INTO gold.dim_motivo (IdMotivo, NombreMotivo, Responsable, DaAccion)
        VALUES (0, 'No corresponde', NULL, 0);

        DELETE FROM gold.hecho_movimiento;
        WITH Movimientos AS (
            SELECT
                per.FechaIngreso AS Fecha
                , 'Ingreso' AS TipoMovimiento
                , per.IdServicio
                , per.IdGrupo
                , per.CodigoPersona
                , per.FechaIngreso
                , 0 AS IdMotivo
            FROM lh_retencion.silver.persona AS per
            WHERE per.FechaIngreso > @FechaApertura AND per.FechaIngreso <= @FechaCorte
            UNION ALL
            SELECT
                per.FechaSalida AS Fecha
                , 'Salida' AS TipoMovimiento
                , per.IdServicio
                , per.IdGrupo
                , per.CodigoPersona
                , per.FechaIngreso
                , per.IdMotivo
            FROM lh_retencion.silver.persona AS per
            WHERE per.FechaSalida <= @FechaCorte
        )

        INSERT INTO gold.hecho_movimiento (
            IdFecha, Fecha, TipoMovimiento, IdServicio, IdGrupo, CodigoPersona, IdAntiguedad
            , IdMotivo, CostoSeleccion, CostoSobretiempo, CostoInduccion
        )
        SELECT
            YEAR(mov.Fecha) * 10000 + MONTH(mov.Fecha) * 100 + DAY(mov.Fecha) AS IdFecha
            , mov.Fecha
            , mov.TipoMovimiento
            , mov.IdServicio
            , mov.IdGrupo
            , mov.CodigoPersona
            , CASE
                WHEN mov.Fecha <= DATEADD(MONTH, 3, mov.FechaIngreso) THEN 1
                WHEN mov.Fecha <= DATEADD(MONTH, 12, mov.FechaIngreso) THEN 2
                WHEN mov.Fecha <= DATEADD(MONTH, 36, mov.FechaIngreso) THEN 3
                ELSE 4
            END AS IdAntiguedad
            , mov.IdMotivo
            , IIF(mov.TipoMovimiento = 'Salida', gru.CostoSeleccion, 0) AS CostoSeleccion
            , IIF(mov.TipoMovimiento = 'Salida', gru.CostoSobretiempo, 0) AS CostoSobretiempo
            , IIF(mov.TipoMovimiento = 'Salida', gru.CostoInduccion, 0) AS CostoInduccion
        FROM Movimientos AS mov
        INNER JOIN gold.dim_grupo AS gru
            ON mov.IdGrupo = gru.IdGrupo;

        DELETE FROM gold.hecho_dotacion_mes;
        WITH Cierres AS (
            SELECT
                fec.IdFecha
                , fec.Fecha
            FROM gold.dim_fecha AS fec
            WHERE
                fec.Fecha = EOMONTH(fec.Fecha)
                AND fec.Fecha >= @FechaApertura
                AND fec.Fecha <= @FechaCorte
        )

        INSERT INTO gold.hecho_dotacion_mes (
            IdFecha, FechaCierre, IdServicio, IdGrupo, CodigoPersona, IdAntiguedad
        )
        SELECT
            cie.IdFecha
            , cie.Fecha
            , per.IdServicio
            , per.IdGrupo
            , per.CodigoPersona
            , CASE
                WHEN cie.Fecha <= DATEADD(MONTH, 3, per.FechaIngreso) THEN 1
                WHEN cie.Fecha <= DATEADD(MONTH, 12, per.FechaIngreso) THEN 2
                WHEN cie.Fecha <= DATEADD(MONTH, 36, per.FechaIngreso) THEN 3
                ELSE 4
            END AS IdAntiguedad
        FROM Cierres AS cie
        INNER JOIN lh_retencion.silver.persona AS per
            -- Quien sale el día del cierre ya no cuenta.
            ON
                cie.Fecha >= per.FechaIngreso
                AND (per.FechaSalida IS NULL OR cie.Fecha < per.FechaSalida);

        DELETE FROM gold.hecho_plaza;
        INSERT INTO gold.hecho_plaza (
            IdPlaza, IdFecha, IdServicio, IdGrupo, FechaApertura, FechaCobertura, DiasParaCubrir
        )
        SELECT
            pla.IdPlaza
            , YEAR(pla.FechaApertura) * 10000
            + MONTH(pla.FechaApertura) * 100
            + DAY(pla.FechaApertura) AS IdFecha
            , pla.IdServicio
            , pla.IdGrupo
            , pla.FechaApertura
            , pla.FechaCobertura
            , DATEDIFF(DAY, pla.FechaApertura, pla.FechaCobertura) AS DiasParaCubrir
        FROM lh_retencion.silver.plaza AS pla
        WHERE pla.FechaApertura <= @FechaCorte;

        DELETE FROM gold.hecho_contrato;
        INSERT INTO gold.hecho_contrato (
            IdContrato, IdFecha, CodigoPersona, IdServicio, IdGrupo, IdTipoContrato, FechaInicio
            , FechaVencimiento, FechaFinEfectivo
        )
        SELECT
            con.IdContrato
            , YEAR(con.FechaInicio) * 10000
            + MONTH(con.FechaInicio) * 100
            + DAY(con.FechaInicio) AS IdFecha
            , con.CodigoPersona
            , per.IdServicio
            , per.IdGrupo
            , con.IdTipoContrato
            , con.FechaInicio
            , con.FechaVencimiento
            -- El menor entre el vencimiento y la salida; vacío si no tiene ninguno.
            , CASE
                WHEN per.FechaSalida IS NULL THEN con.FechaVencimiento
                WHEN con.FechaVencimiento < per.FechaSalida THEN con.FechaVencimiento
                ELSE per.FechaSalida
            END AS FechaFinEfectivo
        FROM lh_retencion.silver.contrato AS con
        INNER JOIN lh_retencion.silver.persona AS per
            ON con.CodigoPersona = per.CodigoPersona
        WHERE con.FechaInicio <= @FechaCorte;

        -- R9: la dotación de cada cierre sale de la anterior más ingresos menos salidas.
        WITH Cambios AS (
            SELECT
                EOMONTH(dot.FechaCierre) AS FechaCierre
                , dot.IdServicio
                , dot.IdGrupo
                , 1 AS Personas
            FROM gold.hecho_dotacion_mes AS dot
            UNION ALL
            SELECT
                EOMONTH(dot.FechaCierre, 1) AS FechaCierre
                , dot.IdServicio
                , dot.IdGrupo
                , -1 AS Personas
            FROM gold.hecho_dotacion_mes AS dot
            UNION ALL
            SELECT
                EOMONTH(mov.Fecha) AS FechaCierre
                , mov.IdServicio
                , mov.IdGrupo
                , IIF(mov.TipoMovimiento = 'Ingreso', -1, 1) AS Personas
            FROM gold.hecho_movimiento AS mov
        )

        , Descuadres AS (
            SELECT cam.FechaCierre
            FROM Cambios AS cam
            WHERE cam.FechaCierre > @FechaApertura AND cam.FechaCierre <= @FechaCorte
            GROUP BY cam.FechaCierre, cam.IdServicio, cam.IdGrupo
            HAVING SUM(cam.Personas) <> 0
        )

        SELECT
            @Mensaje = CONCAT(
                'R9: ', COUNT(*), ' celdas de dotación no concilian, desde ', MIN(dsc.FechaCierre)
            )
        FROM Descuadres AS dsc
        HAVING COUNT(*) > 0;

        IF @Mensaje IS NOT NULL
            THROW 50009, @Mensaje, 1;

        -- R10: las plazas cubiertas del mes son sus ingresos. Una diferencia solo pasa si la explica
        -- una persona nueva en cuarentena del mismo mes y servicio.
        WITH Altas AS (
            SELECT
                EOMONTH(pla.FechaCobertura) AS FechaCierre
                , pla.IdServicio
                , pla.IdGrupo
                , 1 AS Plazas
            FROM gold.hecho_plaza AS pla
            WHERE pla.FechaCobertura > @FechaApertura AND pla.FechaCobertura <= @FechaCorte
            UNION ALL
            SELECT
                EOMONTH(mov.Fecha) AS FechaCierre
                , mov.IdServicio
                , mov.IdGrupo
                , -1 AS Plazas
            FROM gold.hecho_movimiento AS mov
            WHERE mov.TipoMovimiento = 'Ingreso'
        )

        , Celdas AS (
            SELECT
                alt.FechaCierre
                , alt.IdServicio
                , SUM(alt.Plazas) AS Diferencia
            FROM Altas AS alt
            GROUP BY alt.FechaCierre, alt.IdServicio, alt.IdGrupo
            HAVING SUM(alt.Plazas) <> 0
        )

        , Diferencias AS (
            SELECT
                cel.FechaCierre
                , cel.IdServicio
                , SUM(cel.Diferencia) AS Diferencia
            FROM Celdas AS cel
            GROUP BY cel.FechaCierre, cel.IdServicio
        )

        , Apartadas AS (
            SELECT DISTINCT
                CAST(JSON_VALUE(hal.Fila, '$.IdServicio') AS SMALLINT) AS IdServicio
                , JSON_VALUE(hal.Fila, '$.CodigoPersona') AS CodigoPersona
                , EOMONTH(CAST(JSON_VALUE(hal.Fila, '$.FechaIngreso') AS DATE)) AS FechaCierre
            FROM lh_retencion.silver.hallazgo AS hal
            WHERE hal.Tabla = 'persona' AND hal.Accion = 'cuarentena'
        )

        , Explicadas AS (
            SELECT
                apa.FechaCierre
                , apa.IdServicio
                , COUNT(*) AS Personas
            FROM Apartadas AS apa
            LEFT JOIN gold.dim_persona AS per
                ON apa.CodigoPersona = per.CodigoPersona
            WHERE per.CodigoPersona IS NULL
            GROUP BY apa.FechaCierre, apa.IdServicio
        )

        SELECT
            @Mensaje = CONCAT(
                'R10: ', COUNT(*), ' meses y servicios no concilian, desde ', MIN(dif.FechaCierre)
            )
        FROM Diferencias AS dif
        LEFT JOIN Explicadas AS exl
            ON dif.FechaCierre = exl.FechaCierre AND dif.IdServicio = exl.IdServicio
        WHERE dif.Diferencia <> COALESCE(exl.Personas, 0)
        HAVING COUNT(*) > 0;

        IF @Mensaje IS NOT NULL
            THROW 50010, @Mensaje, 1;

        -- R6 y R12 avisan sin detener la carga.
        DELETE FROM gold.aviso_calidad;
        WITH Cobertura AS (
            SELECT
                dot.FechaCierre
                , COUNT(*) AS Dotacion
                , COUNT(con.CodigoPersona) AS ConContrato
            FROM gold.hecho_dotacion_mes AS dot
            LEFT JOIN gold.hecho_contrato AS con
                ON
                    dot.CodigoPersona = con.CodigoPersona
                    AND dot.FechaCierre >= con.FechaInicio
                    AND (con.FechaFinEfectivo IS NULL OR dot.FechaCierre <= con.FechaFinEfectivo)
            GROUP BY dot.FechaCierre
        )

        , Volumen AS (
            SELECT
                cob.FechaCierre
                , cob.Dotacion
                , cob.ConContrato
                , LAG(cob.Dotacion) OVER (ORDER BY cob.FechaCierre) AS DotacionAnterior
            FROM Cobertura AS cob
        )

        INSERT INTO gold.aviso_calidad (Regla, FechaCierre, Detalle)
        SELECT
            'R6' AS Regla
            , vol.FechaCierre
            , CONCAT(vol.ConContrato, ' de ', vol.Dotacion, ' personas con contrato vigente') AS Detalle
        FROM Volumen AS vol
        WHERE vol.ConContrato * 100 < vol.Dotacion * 99
        UNION ALL
        SELECT
            'R12' AS Regla
            , vol.FechaCierre
            , CONCAT('La dotación pasa de ', vol.DotacionAnterior, ' a ', vol.Dotacion) AS Detalle
        FROM Volumen AS vol
        WHERE ABS(vol.Dotacion - vol.DotacionAnterior) * 100 > vol.DotacionAnterior * 5;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
