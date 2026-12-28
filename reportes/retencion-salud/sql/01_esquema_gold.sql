-- Propósito : crea la capa gold del Warehouse, con 6 dimensiones, 4 hechos y el registro de avisos.
-- Entradas  : ninguna; las filas las escribe gold.CargarGold.
-- Salidas   : el esquema gold y sus tablas, vacías.
-- Ejecución : en el Warehouse de Fabric, antes de 02_cargar_gold.sql; reejecutable.
IF SCHEMA_ID('gold') IS NULL
    EXEC ('CREATE SCHEMA gold;');

IF OBJECT_ID('gold.dim_fecha', 'U') IS NULL
    CREATE TABLE gold.dim_fecha (
        IdFecha INT NOT NULL
        , Fecha DATE NOT NULL
        , Anio SMALLINT NOT NULL
        , NumeroMes SMALLINT NOT NULL
        , NombreMes VARCHAR(10) NOT NULL
        , NumeroDiaSemana SMALLINT NOT NULL
        , NombreDia VARCHAR(10) NOT NULL
        , PrimerDiaMes DATE NOT NULL
    );

IF OBJECT_ID('gold.dim_servicio', 'U') IS NULL
    CREATE TABLE gold.dim_servicio (
        IdServicio SMALLINT NOT NULL
        , NombreServicio VARCHAR(40) NOT NULL
    );

IF OBJECT_ID('gold.dim_grupo', 'U') IS NULL
    CREATE TABLE gold.dim_grupo (
        IdGrupo SMALLINT NOT NULL
        , NombreGrupo VARCHAR(20) NOT NULL
        , CostoSeleccion INT NOT NULL
        , CostoSobretiempo INT NOT NULL
        , CostoInduccion INT NOT NULL
    );

IF OBJECT_ID('gold.dim_persona', 'U') IS NULL
    CREATE TABLE gold.dim_persona (
        CodigoPersona VARCHAR(8) NOT NULL
        , FechaIngreso DATE NOT NULL
    );

IF OBJECT_ID('gold.dim_antiguedad', 'U') IS NULL
    CREATE TABLE gold.dim_antiguedad (
        IdAntiguedad SMALLINT NOT NULL
        , NombreAntiguedad VARCHAR(20) NOT NULL
    );

IF OBJECT_ID('gold.dim_motivo', 'U') IS NULL
    CREATE TABLE gold.dim_motivo (
        IdMotivo SMALLINT NOT NULL
        , NombreMotivo VARCHAR(40) NOT NULL
        , Responsable VARCHAR(20) NULL
        , DaAccion BIT NOT NULL
    );

IF OBJECT_ID('gold.hecho_movimiento', 'U') IS NULL
    CREATE TABLE gold.hecho_movimiento (
        IdFecha INT NOT NULL
        , Fecha DATE NOT NULL
        , TipoMovimiento VARCHAR(7) NOT NULL
        , IdServicio SMALLINT NOT NULL
        , IdGrupo SMALLINT NOT NULL
        , CodigoPersona VARCHAR(8) NOT NULL
        , IdAntiguedad SMALLINT NOT NULL
        , IdMotivo SMALLINT NOT NULL
        , CostoSeleccion INT NOT NULL
        , CostoSobretiempo INT NOT NULL
        , CostoInduccion INT NOT NULL
    );

IF OBJECT_ID('gold.hecho_dotacion_mes', 'U') IS NULL
    CREATE TABLE gold.hecho_dotacion_mes (
        IdFecha INT NOT NULL
        , FechaCierre DATE NOT NULL
        , IdServicio SMALLINT NOT NULL
        , IdGrupo SMALLINT NOT NULL
        , CodigoPersona VARCHAR(8) NOT NULL
        , IdAntiguedad SMALLINT NOT NULL
    );

IF OBJECT_ID('gold.hecho_plaza', 'U') IS NULL
    CREATE TABLE gold.hecho_plaza (
        IdPlaza INT NOT NULL
        , IdFecha INT NOT NULL
        , IdServicio SMALLINT NOT NULL
        , IdGrupo SMALLINT NOT NULL
        , FechaApertura DATE NOT NULL
        , FechaCobertura DATE NULL
        , DiasParaCubrir INT NULL
    );

IF OBJECT_ID('gold.hecho_contrato', 'U') IS NULL
    CREATE TABLE gold.hecho_contrato (
        IdContrato INT NOT NULL
        , IdFecha INT NOT NULL
        , CodigoPersona VARCHAR(8) NOT NULL
        , IdServicio SMALLINT NOT NULL
        , IdGrupo SMALLINT NOT NULL
        , IdTipoContrato SMALLINT NOT NULL
        , FechaInicio DATE NOT NULL
        , FechaVencimiento DATE NULL
        , FechaFinEfectivo DATE NULL
    );

IF OBJECT_ID('gold.aviso_calidad', 'U') IS NULL
    CREATE TABLE gold.aviso_calidad (
        Regla VARCHAR(3) NOT NULL
        , FechaCierre DATE NOT NULL
        , Detalle VARCHAR(200) NOT NULL
    );
