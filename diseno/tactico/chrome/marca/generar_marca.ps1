<#
.SYNOPSIS
    Dibuja el monograma neutro de muestra y deja los archivos que lee el generador del chrome.

.DESCRIPTION
    Propósito : dibuja la letra de una marca en un PNG transparente.
    Entradas  : la letra, su color, el lado del PNG y la carpeta de salida, como parámetros.
    Salidas   : marca.png, marca.dataurl.txt (data URL en una línea) y marca.meta.json (tamaño y
                matriz del recorte), en la carpeta de salida.
    Ejecución : powershell -File diseno/tactico/chrome/marca/generar_marca.ps1; es reejecutable y
                sobrescribe las tres salidas. Sin carpeta de salida deja la marca de muestra del
                nivel táctico junto a este script; cada reporte genera la de su empresa ficticia
                en su propia carpeta y la declara en los assets de su spec.

.PARAMETER Letra
    Letra del monograma.

.PARAMETER ColorMarca
    Color de la letra en hexadecimal (#RRGGBB); por defecto, el token accion del nivel.

.PARAMETER LadoPixeles
    Lado del PNG cuadrado, en píxeles.

.PARAMETER Destino
    Carpeta donde se escriben las tres salidas; se crea si no existe. Por defecto, la de este script.

.EXAMPLE
    powershell -File diseno/tactico/chrome/marca/generar_marca.ps1 -Letra M -ColorMarca '#2952B8'

.EXAMPLE
    powershell -File diseno/tactico/chrome/marca/generar_marca.ps1 -Letra C -ColorMarca '#16191D' -Destino reportes/operaciones-mineria/diseno/chrome/marca
#>
[CmdletBinding()]
param(
    [ValidateLength(1, 1)]
    [string] $Letra = 'M',

    [ValidatePattern('^#[0-9A-Fa-f]{6}$')]
    [string] $ColorMarca = '#2952B8',

    [ValidateRange(48, 1024)]
    [int] $LadoPixeles = 144,

    [string] $Destino
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.Drawing

# El alto de la letra deja aire dentro del círculo blanco que dibuja la cabecera.
$ProporcionAltoLetra = 0.92

# En PowerShell 5.1, $PSScriptRoot llega vacío al valor por defecto de un parámetro: se resuelve aquí.
if (-not $Destino) {
    $Destino = $PSScriptRoot
}
# System.Drawing resuelve una ruta relativa contra su propio directorio, no contra el de la sesión.
$carpeta = (New-Item -ItemType Directory -Path $Destino -Force).FullName
$rutaPng = Join-Path -Path $carpeta -ChildPath 'marca.png'
$rutaDataUrl = Join-Path -Path $carpeta -ChildPath 'marca.dataurl.txt'
$rutaMeta = Join-Path -Path $carpeta -ChildPath 'marca.meta.json'

$lienzo = New-Object -TypeName System.Drawing.Bitmap -ArgumentList $LadoPixeles, $LadoPixeles
$grafico = [System.Drawing.Graphics]::FromImage($lienzo)
$familia = New-Object -TypeName System.Drawing.FontFamily -ArgumentList 'Segoe UI'
$figura = New-Object -TypeName System.Drawing.Drawing2D.GraphicsPath
$pincel = New-Object -TypeName System.Drawing.SolidBrush -ArgumentList ([System.Drawing.ColorTranslator]::FromHtml($ColorMarca))
try {
    $grafico.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $grafico.Clear([System.Drawing.Color]::Transparent)
    $figura.AddString(
        $Letra,
        $familia,
        [int] [System.Drawing.FontStyle]::Bold,
        [single] ($LadoPixeles * $ProporcionAltoLetra),
        (New-Object -TypeName System.Drawing.PointF -ArgumentList 0, 0),
        [System.Drawing.StringFormat]::GenericTypographic
    )
    # La letra se centra por el contorno dibujado, no por la caja de la fuente.
    $caja = $figura.GetBounds()
    $grafico.TranslateTransform(
        [single] (($LadoPixeles - $caja.Width) / 2 - $caja.X),
        [single] (($LadoPixeles - $caja.Height) / 2 - $caja.Y)
    )
    $grafico.FillPath($pincel, $figura)
    $lienzo.Save($rutaPng, [System.Drawing.Imaging.ImageFormat]::Png)
}
finally {
    $pincel.Dispose()
    $figura.Dispose()
    $familia.Dispose()
    $grafico.Dispose()
    $lienzo.Dispose()
}

$base64 = [Convert]::ToBase64String([System.IO.File]::ReadAllBytes($rutaPng))
$utf8SinBom = New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $false
[System.IO.File]::WriteAllText($rutaDataUrl, "data:image/png;base64,$base64`n", $utf8SinBom)

# El patrón del SVG usa unidades del cuadro del objeto: la imagen se escala a 1 dividiendo por su lado.
$escala = [Math]::Round(1 / $LadoPixeles, 8).ToString([System.Globalization.CultureInfo]::InvariantCulture)
$meta = [ordered]@{
    patternTransformMatrix = "$escala 0 0 $escala 0 0"
    imageWidth = $LadoPixeles
    imageHeight = $LadoPixeles
}
$textoMeta = ($meta | ConvertTo-Json) -replace "`r`n", "`n"
[System.IO.File]::WriteAllText($rutaMeta, "$textoMeta`n", $utf8SinBom)
Write-Verbose "Generada la marca en $rutaPng"
