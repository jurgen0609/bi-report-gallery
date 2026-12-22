<#
.SYNOPSIS
    Mide en Power BI Desktop las cifras de control de un reporte y escribe la evidencia del cuadre.

.DESCRIPTION
    Entradas  : el PBIP de reportes/<Reporte>/pbip (abierto en Desktop o cerrado: el script lo abre),
                las consultas reportes/<Reporte>/qa/cuadre*.dax (una o varias, en orden de nombre), que devuelven Codigo, Obtenido y,
                opcional, Texto, la DLL de ADOMD del GAC y pbip-estado.ps1 de pbi-toolkit.
    Salidas   : reportes/<Reporte>/qa/cuadre-modelo.json, que escribe herramientas.cuadre_modelo. El
                código de salida es el de ese módulo: 0 si todo cuadra, 1 si no.
    Ejecución : a mano, en local, antes de cada commit que toque el TMDL; solo lectura sobre el
                modelo. Si el script abrió Desktop, lo cierra sin guardar y comprueba que el PBIP no
                cambió; en ese caso, unos cambios sin guardar al abrir solo dan un aviso. Con un
                Desktop abierto por la persona y cambios sin guardar, se detiene. Reejecutable.

.PARAMETER Reporte
    Nombre de la carpeta del reporte dentro de reportes/.

.PARAMETER RutaPbipEstado
    Ruta de pbip-estado.ps1 (carpeta tools del plugin pbi-toolkit).

.PARAMETER IntentosPorConsulta
    Veces que se intenta cada consulta antes de dar el cuadre por fallido.

.PARAMETER EsperaPuertoSegundos
    Segundos que se espera a que el motor de Desktop publique su puerto.

.PARAMETER Refrescar
    Refresca el modelo completo antes de medir, con refrescar-modelo.ps1 (junto a pbip-estado.ps1). Hace falta
    cuando el TMDL cambió una tabla o una columna: la caché local deja de servir y Desktop abre sin datos.
    Solo aplica si el script abrió Desktop.

.EXAMPLE
    .\herramientas\cuadrar_modelo.ps1 -Reporte finanzas -RutaPbipEstado C:\ruta\pbip-estado.ps1
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string] $Reporte,

    [Parameter(Mandatory)]
    [ValidateScript({ Test-Path -LiteralPath $_ -PathType Leaf })]
    [string] $RutaPbipEstado,

    [int] $EsperaPuertoSegundos = 120,

    [int] $IntentosPorConsulta = 2,

    [switch] $Refrescar
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RaizRepo = Split-Path -Path $PSScriptRoot -Parent
$CarpetaReporte = Join-Path -Path $RaizRepo -ChildPath "reportes\$Reporte"
$CarpetaPbip = Join-Path -Path $CarpetaReporte -ChildPath 'pbip'
$CarpetaQa = Join-Path -Path $CarpetaReporte -ChildPath 'qa'
$RutaPython = Join-Path -Path $RaizRepo -ChildPath '.venv\Scripts\python.exe'
# Tabular Editor de esta PC no trae el cliente ADOMD; el del GAC lo instala Desktop.
$RutaAdomd = Join-Path -Path $env:WINDIR -ChildPath ('Microsoft.NET\assembly\GAC_MSIL\Microsoft.AnalysisServices.AdomdClient\' +
    'v4.0_15.0.0.0__89845dcd8080cc91\Microsoft.AnalysisServices.AdomdClient.dll')
$VeredictoAbierto = 'ABIERTO_OK'

function Get-HuellaPbip {
    <#
    .SYNOPSIS
        Devuelve la huella sha256 de los archivos del PBIP, sin la caché local de Desktop.
    .PARAMETER Carpeta
        Carpeta que contiene el .pbip.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string] $Carpeta
    )

    $lineas = Get-ChildItem -LiteralPath $Carpeta -Recurse -File |
        Where-Object { $_.FullName -notmatch '\\\.pbi\\' } |
        Sort-Object -Property FullName |
        ForEach-Object {
            $relativa = $_.FullName.Substring($Carpeta.Length)
            "$relativa $((Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash)"
        }
    $bytes = [Text.Encoding]::UTF8.GetBytes(($lineas -join "`n"))
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($sha.ComputeHash($bytes)) -replace '-', ''
    }
    finally {
        $sha.Dispose()
    }
}

function Get-PuertoCuadre {
    <#
    .SYNOPSIS
        Devuelve el puerto en el que escucha el motor tabular (msmdsrv) de una instancia de Desktop.
    .PARAMETER IdDesktop
        Id del proceso PBIDesktop.
    .PARAMETER EsperaSegundos
        Segundos que se espera a que el puerto aparezca.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [int] $IdDesktop,

        [Parameter(Mandatory)]
        [int] $EsperaSegundos
    )

    $limite = (Get-Date).AddSeconds($EsperaSegundos)
    do {
        $motor = Get-CimInstance -ClassName Win32_Process -Filter "Name = 'msmdsrv.exe' AND ParentProcessId = $IdDesktop"
        if ($null -ne $motor) {
            $escucha = @(Get-NetTCPConnection -OwningProcess $motor.ProcessId -State Listen -ErrorAction SilentlyContinue)
            if ($escucha.Count -gt 0) { return $escucha[0].LocalPort }
        }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $limite)
    throw "El motor de Desktop (pid $IdDesktop) no publicó su puerto en $EsperaSegundos s"
}

function Get-CifraModelo {
    <#
    .SYNOPSIS
        Ejecuta la consulta del cuadre por ADOMD y devuelve una fila por cifra.
    .PARAMETER Puerto
        Puerto del motor tabular de Desktop.
    .PARAMETER Consulta
        Texto de la consulta DAX.
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [int] $Puerto,

        [Parameter(Mandatory)]
        [string] $Consulta
    )

    Add-Type -Path $RutaAdomd
    $conexion = New-Object -TypeName Microsoft.AnalysisServices.AdomdClient.AdomdConnection -ArgumentList "Data Source=localhost:$Puerto"
    $conexion.Open()
    try {
        # El motor de Desktop acumula memoria entre consultas: se vacía su caché antes de cada una.
        try {
            $limpieza = $conexion.CreateCommand()
            $limpieza.CommandText = "<ClearCache xmlns=`"http://schemas.microsoft.com/analysisservices/2003/engine`"><Object><DatabaseID>$($conexion.Database)</DatabaseID></Object></ClearCache>"
            $null = $limpieza.ExecuteNonQuery()
        }
        catch {
            Write-Verbose "No se pudo vaciar la caché del motor: $($_.Exception.Message)"
        }
        $comando = $conexion.CreateCommand()
        $comando.CommandText = $Consulta
        $lector = $comando.ExecuteReader()
        $cifras = @()
        while ($lector.Read()) {
            # Las columnas llegan como [Codigo], [Obtenido] y, opcional, [Texto], en ese orden.
            $texto = ''
            if ($lector.FieldCount -ge 3 -and -not $lector.IsDBNull(2)) { $texto = [string] $lector.GetValue(2) }
            $obtenido = $null
            if ($texto -ne '') { $obtenido = $texto }
            elseif (-not $lector.IsDBNull(1)) { $obtenido = [double] $lector.GetValue(1) }
            $cifras += [ordered]@{
                codigo = $lector.GetValue(0)
                obtenido = $obtenido
            }
        }
        $lector.Close()
        return $cifras
    }
    finally {
        $conexion.Close()
    }
}

$estado = ((& $RutaPbipEstado -Path $CarpetaPbip -Abrir) -join "`n") | ConvertFrom-Json
if ($estado.veredicto -ne $VeredictoAbierto) {
    throw "Desktop no está listo con el PBIP ($($estado.veredicto)): $($estado.accion)"
}
if ($estado.bridge.hasUnsavedChanges) {
    # Un Desktop que abrió el script no tiene trabajo de la persona: sobre un PBIP generado por fuera
    # reporta cambios sin guardar al cargarlo, y la huella antes y después del cierre cubre ese caso.
    if ($estado.lanzado) {
        Write-Warning 'Desktop reporta cambios sin guardar tras abrirlo el script: se mide igual'
    }
    # Con una instancia abierta por la persona, el modelo en memoria no es el TMDL en disco.
    else {
        throw 'Desktop tiene cambios sin guardar: guardar o descartar antes de medir'
    }
}
$idDesktop = [int] $estado.bridge.pid
$huellaAntes = if ($estado.lanzado) { Get-HuellaPbip -Carpeta $CarpetaPbip } else { $null }
$rutaMedicion = Join-Path -Path $env:TEMP -ChildPath "cuadre-medicion-$([guid]::NewGuid()).json"

try {
    if ($Refrescar) {
        if (-not $estado.lanzado) {
            throw 'Refrescar solo aplica a un Desktop que abrió el script: con uno abierto por la persona no se toca'
        }
        $rutaRefresco = Join-Path -Path (Split-Path -Path $RutaPbipEstado -Parent) -ChildPath 'refrescar-modelo.ps1'
        $resultadoRefresco = ((& $rutaRefresco -Path $CarpetaPbip) -join "`n") | ConvertFrom-Json
        if (-not $resultadoRefresco.ok) {
            throw "El refresco del modelo falló: $($resultadoRefresco.mensajes -join '; ')"
        }
    }
    $puerto = Get-PuertoCuadre -IdDesktop $idDesktop -EsperaSegundos $EsperaPuertoSegundos
    # Un modelo grande no cabe en una sola consulta (el motor de Desktop topa con 4 GB): se parte en archivos.
    $archivosConsulta = @(Get-ChildItem -LiteralPath $CarpetaQa -Filter 'cuadre*.dax' | Sort-Object -Property Name)
    if ($archivosConsulta.Count -eq 0) {
        throw "Falta la consulta del cuadre: $CarpetaQa\cuadre.dax"
    }
    $cifrasMedidas = @()
    foreach ($archivo in $archivosConsulta) {
        $consulta = Get-Content -LiteralPath $archivo.FullName -Raw -Encoding UTF8
        for ($intento = 1; $intento -le $IntentosPorConsulta; $intento++) {
            try {
                $cifrasMedidas += @(Get-CifraModelo -Puerto $puerto -Consulta $consulta)
                break
            }
            catch {
                if ($intento -eq $IntentosPorConsulta) {
                    throw "Falló la consulta $($archivo.Name): $($_.Exception.Message)"
                }
                Write-Warning "Reintento de $($archivo.Name) por: $($_.Exception.Message)"
                Start-Sleep -Seconds 10
            }
        }
    }
    $medicion = [ordered]@{
        medido = (Get-Date).ToString('yyyy-MM-dd HH:mm')
        desktop = (Get-Process -Id $idDesktop).MainModule.FileVersionInfo.ProductVersion
        cifras = $cifrasMedidas
    }
    $medicion | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $rutaMedicion -Encoding UTF8
    Write-Verbose "Medidas $($medicion.cifras.Count) cifras en Desktop $($medicion.desktop)"
}
finally {
    # Solo se cierra la instancia que abrió el script; una abierta por la persona queda como estaba.
    if ($estado.lanzado) {
        Stop-Process -Id $idDesktop
        Wait-Process -Id $idDesktop -Timeout 60 -ErrorAction SilentlyContinue
        if ((Get-HuellaPbip -Carpeta $CarpetaPbip) -ne $huellaAntes) {
            Write-Error 'El PBIP en disco cambió al cerrar Desktop: revisar git diff antes de seguir'
        }
    }
}

Push-Location -Path $RaizRepo
try {
    & $RutaPython -m herramientas.cuadre_modelo --reporte $Reporte --medicion $rutaMedicion
    $codigoSalida = $LASTEXITCODE
}
finally {
    Pop-Location
    Remove-Item -LiteralPath $rutaMedicion -ErrorAction SilentlyContinue
}
exit $codigoSalida
