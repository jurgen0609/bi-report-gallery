<#
.SYNOPSIS
    Prueba en Power BI Desktop la seguridad por servicio de Retención, cuenta por cuenta, y escribe su evidencia.

.DESCRIPTION
    Entradas  : el PBIP de prueba que arma herramientas.armar_copia_interna (la seguridad de la copia interna sobre
                los Parquet), reportes/retencion-salud/qa/rls.dax y cuadre*.dax, la DLL de ADOMD del GAC y
                pbip-estado.ps1 y refrescar-modelo.ps1 de pbi-toolkit.
    Salidas   : reportes/retencion-salud/qa/rls.json, que escribe herramientas.evaluar_rls. El código de salida es
                el de ese módulo: 0 si todo cumple, 1 si no.
    Ejecución : a mano, en local, cuando cambia el modelo. Abre su propio Desktop sobre una carpeta temporal, lo
                cierra al terminar y borra la carpeta. Solo lectura sobre el repo, salvo la evidencia. Reejecutable.

.PARAMETER RutaPbipEstado
    Ruta de pbip-estado.ps1 (carpeta tools del plugin pbi-toolkit).

.PARAMETER Lanzador
    Ruta del .ps1 que abre el PBIP en lugar de Start-Process; sin él, el que declare pbip-estado.ps1.

.EXAMPLE
    .\herramientas\probar_rls.ps1 -RutaPbipEstado C:\ruta\pbip-estado.ps1 -Lanzador C:\ruta\lanzar_desktop.ps1
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateScript({ Test-Path -LiteralPath $_ -PathType Leaf })]
    [string] $RutaPbipEstado,

    [string] $Lanzador
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RaizRepo = Split-Path -Path $PSScriptRoot -Parent
$CarpetaQa = Join-Path -Path $RaizRepo -ChildPath 'reportes\retencion-salud\qa'
$RutaPython = Join-Path -Path $RaizRepo -ChildPath '.venv\Scripts\python.exe'
$RutaAdomd = Join-Path -Path $env:WINDIR -ChildPath ('Microsoft.NET\assembly\GAC_MSIL\Microsoft.AnalysisServices.AdomdClient\' +
    'v4.0_15.0.0.0__89845dcd8080cc91\Microsoft.AnalysisServices.AdomdClient.dll')
$Rol = 'Lector por servicio'
$CuentaDeControl = 'rrhh@example.com'

function Get-CadenaConexion {
    <#
    .SYNOPSIS
        Arma la cadena de conexión al motor de Desktop, sin rol o actuando como una cuenta.
    .PARAMETER Puerto
        Puerto del motor tabular.
    .PARAMETER Cuenta
        Cuenta que consulta; vacía, sin seguridad.
    #>
    [CmdletBinding()]
    [OutputType([string])]
    param(
        [Parameter(Mandatory)]
        [int] $Puerto,

        [string] $Cuenta
    )

    if (-not $Cuenta) { return "Data Source=localhost:$Puerto" }
    $usuario = "<UserName>$Cuenta</UserName><BypassAuthorization>true</BypassAuthorization>"
    $propiedades = "<Properties>$usuario<RestrictRoles>$Rol</RestrictRoles></Properties>"
    # Sin Roles, USERPRINCIPALNAME devuelve la cuenta pero la seguridad no se aplica.
    return "Data Source=localhost:$Puerto;Roles=$Rol;Authentication Scheme=ActAs;Ext Auth Info=$propiedades"
}

function Invoke-ConsultaDax {
    <#
    .SYNOPSIS
        Ejecuta una consulta DAX y devuelve un arreglo de filas por cada EVALUATE.
    .PARAMETER Cadena
        Cadena de conexión.
    .PARAMETER Consulta
        Texto de la consulta.
    #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param(
        [Parameter(Mandatory)]
        [string] $Cadena,

        [Parameter(Mandatory)]
        [string] $Consulta
    )

    $conexion = New-Object -TypeName Microsoft.AnalysisServices.AdomdClient.AdomdConnection -ArgumentList $Cadena
    $conexion.Open()
    try {
        $comando = $conexion.CreateCommand()
        $comando.CommandText = $Consulta
        $lector = $comando.ExecuteReader()
        $resultados = New-Object -TypeName System.Collections.Generic.List[object]
        do {
            $filas = New-Object -TypeName System.Collections.Generic.List[object]
            while ($lector.Read()) {
                $fila = [ordered]@{}
                for ($indice = 0; $indice -lt $lector.FieldCount; $indice++) {
                    # La columna llega como Tabla[Columna] o [Columna]: se queda con el nombre.
                    $nombre = $lector.GetName($indice) -replace '^.*\[(.+)\]$', '$1'
                    $fila[$nombre] = if ($lector.IsDBNull($indice)) { $null } else { $lector.GetValue($indice) }
                }
                $filas.Add($fila)
            }
            $resultados.Add($filas.ToArray())
        } while ($lector.NextResult())
        $lector.Close()
        return , $resultados.ToArray()
    }
    finally {
        $conexion.Close()
    }
}

function Get-Lectura {
    <#
    .SYNOPSIS
        Devuelve las filas y las cifras de rls.dax que ve una cuenta.
    .PARAMETER Puerto
        Puerto del motor tabular.
    .PARAMETER Cuenta
        Cuenta que consulta; vacía, sin seguridad.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [int] $Puerto,

        [string] $Cuenta
    )

    $consulta = Get-Content -LiteralPath (Join-Path -Path $CarpetaQa -ChildPath 'rls.dax') -Raw -Encoding UTF8
    $resultados = Invoke-ConsultaDax -Cadena (Get-CadenaConexion -Puerto $Puerto -Cuenta $Cuenta) -Consulta $consulta
    return [ordered]@{ filas = @($resultados[0]); cifras = @($resultados[1]) }
}

function Get-Cuadre {
    <#
    .SYNOPSIS
        Devuelve las cifras de todas las consultas del cuadre que ve una cuenta.
    .PARAMETER Puerto
        Puerto del motor tabular.
    .PARAMETER Cuenta
        Cuenta que consulta; vacía, sin seguridad.
    #>
    [CmdletBinding()]
    [OutputType([object[]])]
    param(
        [Parameter(Mandatory)]
        [int] $Puerto,

        [string] $Cuenta
    )

    $cadena = Get-CadenaConexion -Puerto $Puerto -Cuenta $Cuenta
    $cifras = @()
    foreach ($archivo in Get-ChildItem -LiteralPath $CarpetaQa -Filter 'cuadre*.dax' | Sort-Object -Property Name) {
        $consulta = Get-Content -LiteralPath $archivo.FullName -Raw -Encoding UTF8
        foreach ($fila in (Invoke-ConsultaDax -Cadena $cadena -Consulta $consulta)[0]) {
            $obtenido = if ($fila.Contains('Texto') -and $fila['Texto']) { $fila['Texto'] } else { $fila['Obtenido'] }
            $cifras += [ordered]@{ Codigo = $fila['Codigo']; Obtenido = $obtenido }
        }
    }
    return , $cifras
}

$carpetaPrueba = Join-Path -Path $env:TEMP -ChildPath "probar-rls-$([guid]::NewGuid())"
$rutaMedicion = "$carpetaPrueba.json"
$idDesktop = $null

Push-Location -Path $RaizRepo
try {
    & $RutaPython -m herramientas.armar_copia_interna --prueba $carpetaPrueba
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo armar el PBIP de prueba' }
    $cuentas = (& $RutaPython -m herramientas.evaluar_rls --listar-cuentas) | ConvertFrom-Json

    $argumentosEstado = @{ Path = $carpetaPrueba; Abrir = $true }
    if ($Lanzador) { $argumentosEstado['Lanzador'] = $Lanzador }
    $estado = ((& $RutaPbipEstado @argumentosEstado) -join "`n") | ConvertFrom-Json
    if ($estado.lanzado) { $idDesktop = [int] $estado.bridge.pid }
    if ($estado.veredicto -ne 'ABIERTO_OK' -or -not $estado.lanzado) {
        throw "Desktop no abrió el PBIP de prueba ($($estado.veredicto)): $($estado.accion)"
    }

    $rutaRefresco = Join-Path -Path (Split-Path -Path $RutaPbipEstado -Parent) -ChildPath 'refrescar-modelo.ps1'
    $refresco = ((& $rutaRefresco -Path $carpetaPrueba) -join "`n") | ConvertFrom-Json
    if (-not $refresco.ok) { throw "El refresco falló: $($refresco.mensajes -join '; ')" }
    $puerto = [int] $refresco.puerto

    Add-Type -Path $RutaAdomd
    $lecturas = [ordered]@{}
    foreach ($cuenta in $cuentas) {
        $lecturas[$cuenta] = Get-Lectura -Puerto $puerto -Cuenta $cuenta
        # La primera cuenta no tiene acceso: si ve una fila, la seguridad no se está aplicando.
        if ($cuenta -eq $cuentas[0] -and $lecturas[$cuenta].filas.Count -gt 0) {
            throw "$cuenta ve $($lecturas[$cuenta].filas.Count) filas: la seguridad no se aplica"
        }
        Write-Verbose "Leída $cuenta"
    }
    $medicion = [ordered]@{
        medido = (Get-Date).ToString('yyyy-MM-dd HH:mm')
        desktop = (Get-Process -Id $idDesktop).MainModule.FileVersionInfo.ProductVersion
        sin_rol = Get-Lectura -Puerto $puerto
        cuentas = $lecturas
        cuadre = [ordered]@{
            sin_rol = Get-Cuadre -Puerto $puerto
            rrhh = Get-Cuadre -Puerto $puerto -Cuenta $CuentaDeControl
        }
    }
    $medicion | ConvertTo-Json -Depth 6 -Compress | Set-Content -LiteralPath $rutaMedicion -Encoding UTF8

    & $RutaPython -m herramientas.evaluar_rls --medicion $rutaMedicion
    $codigoSalida = $LASTEXITCODE
}
finally {
    Pop-Location
    if ($idDesktop) {
        Stop-Process -Id $idDesktop
        Wait-Process -Id $idDesktop -Timeout 60 -ErrorAction SilentlyContinue
    }
    Remove-Item -LiteralPath $carpetaPrueba, $rutaMedicion -Recurse -Force -ErrorAction SilentlyContinue
}
exit $codigoSalida
