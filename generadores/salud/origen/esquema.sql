-- Propósito : crea el sistema de RRHH de origen del Hospital Arvenia, que guarda el estado actual.
-- Entradas  : ninguna; las filas las escribe cada carga mensual del generador de salud.
-- Salidas   : el esquema rrhh, con los catálogos y las tablas persona, contrato y plaza.
-- Ejecución : en una base SQL de Fabric, antes de la primera carga; reejecutable. Sin ejecutar.
IF SCHEMA_ID(N'rrhh') IS NULL
    EXEC (N'CREATE SCHEMA rrhh;');

IF OBJECT_ID(N'rrhh.servicio', N'U') IS NULL
    CREATE TABLE rrhh.servicio (
        IdServicio TINYINT NOT NULL
        , NombreServicio NVARCHAR(40) NOT NULL
        , CONSTRAINT PK_servicio PRIMARY KEY (IdServicio)
    );

IF OBJECT_ID(N'rrhh.grupo', N'U') IS NULL
    CREATE TABLE rrhh.grupo (
        IdGrupo TINYINT NOT NULL
        , NombreGrupo NVARCHAR(20) NOT NULL
        , CONSTRAINT PK_grupo PRIMARY KEY (IdGrupo)
    );

IF OBJECT_ID(N'rrhh.motivo', N'U') IS NULL
    CREATE TABLE rrhh.motivo (
        IdMotivo TINYINT NOT NULL
        , NombreMotivo NVARCHAR(40) NOT NULL
        , Responsable NVARCHAR(20) NULL
        , DaAccion BIT NOT NULL
        , CONSTRAINT PK_motivo PRIMARY KEY (IdMotivo)
    );

IF OBJECT_ID(N'rrhh.tipo_contrato', N'U') IS NULL
    CREATE TABLE rrhh.tipo_contrato (
        IdTipoContrato TINYINT NOT NULL
        , NombreTipoContrato NVARCHAR(20) NOT NULL
        , CONSTRAINT PK_tipo_contrato PRIMARY KEY (IdTipoContrato)
    );

-- Las tres tablas de movimiento no validan sus datos: los errores nacen en el sistema de origen y
-- la capa silver los detecta. IdFila solo identifica la fila, y admite copias exactas.
IF OBJECT_ID(N'rrhh.persona', N'U') IS NULL
    CREATE TABLE rrhh.persona (
        IdFila INT IDENTITY (1, 1) NOT NULL
        , CodigoPersona VARCHAR(8) NOT NULL
        , IdServicio TINYINT NULL
        , IdGrupo TINYINT NULL
        , FechaIngreso DATE NULL
        , FechaSalida DATE NULL
        , IdMotivo TINYINT NULL
        , CONSTRAINT PK_persona PRIMARY KEY (IdFila)
    );

IF OBJECT_ID(N'rrhh.contrato', N'U') IS NULL
    CREATE TABLE rrhh.contrato (
        IdFila INT IDENTITY (1, 1) NOT NULL
        , IdContrato INT NOT NULL
        , CodigoPersona VARCHAR(8) NOT NULL
        , IdTipoContrato TINYINT NOT NULL
        , FechaInicio DATE NOT NULL
        , FechaVencimiento DATE NULL
        , CONSTRAINT PK_contrato PRIMARY KEY (IdFila)
    );

IF OBJECT_ID(N'rrhh.plaza', N'U') IS NULL
    CREATE TABLE rrhh.plaza (
        IdFila INT IDENTITY (1, 1) NOT NULL
        , IdPlaza INT NOT NULL
        , IdServicio TINYINT NOT NULL
        , IdGrupo TINYINT NOT NULL
        , FechaApertura DATE NOT NULL
        , FechaCobertura DATE NULL
        , CONSTRAINT PK_plaza PRIMARY KEY (IdFila)
    );
