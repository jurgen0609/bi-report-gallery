-- Propósito : registra cada corrida del pipeline mensual, con lo que quedó publicado.
-- Entradas  : gold.hecho_movimiento, gold.hecho_dotacion_mes y lh_retencion.silver.hallazgo.
-- Salidas   : control.corrida, una fila por corrida, y control.RegistrarCorrida.
-- Ejecución : en el Warehouse de Fabric, después de 02_cargar_gold.sql; reejecutable.
IF SCHEMA_ID('control') IS NULL
    EXEC ('CREATE SCHEMA control;');

IF OBJECT_ID('control.corrida', 'U') IS NULL
    CREATE TABLE control.corrida (
        IdCorrida VARCHAR(36) NOT NULL
        , FechaCarga DATE NOT NULL
        , FechaHoraInicio DATETIME2(0) NOT NULL
        , FechaHoraFin DATETIME2(0) NOT NULL
        , Estado VARCHAR(8) NOT NULL
        , CantidadMovimientos INT NOT NULL
        , Dotacion INT NOT NULL
        , CantidadHallazgos INT NOT NULL
        , Detalle VARCHAR(1000) NULL
    );
GO
-- Las cifras salen de lo publicado: tras una corrida fallida son las de la última correcta.
CREATE OR ALTER PROCEDURE control.RegistrarCorrida
    @IdCorrida VARCHAR(36)
    , @FechaCarga DATE
    , @FechaHoraInicio DATETIME2(0)
    , @Estado VARCHAR(8)
    , @Detalle VARCHAR(1000) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO control.corrida (
        IdCorrida, FechaCarga, FechaHoraInicio, FechaHoraFin, Estado, CantidadMovimientos
        , Dotacion, CantidadHallazgos, Detalle
    )
    SELECT
        @IdCorrida AS IdCorrida
        , @FechaCarga AS FechaCarga
        , @FechaHoraInicio AS FechaHoraInicio
        , SYSUTCDATETIME() AS FechaHoraFin
        , @Estado AS Estado
        , (SELECT COUNT(*) FROM gold.hecho_movimiento) AS CantidadMovimientos
        , (
            SELECT COUNT(*)
            FROM gold.hecho_dotacion_mes AS dot
            WHERE dot.FechaCierre = (SELECT MAX(ult.FechaCierre) FROM gold.hecho_dotacion_mes AS ult)
        ) AS Dotacion
        , (SELECT COUNT(*) FROM lh_retencion.silver.hallazgo) AS CantidadHallazgos
        , NULLIF(@Detalle, '') AS Detalle;
END;
