# Hangar Ledger: screenshot + Windows built-in OCR.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scan.ps1 -Out C:\path\shot.png [-Image existing.png]
# Prints JSON {"raw": [...lines], "boost": [...lines]}; each line is {t, x, y, w, h, words:[{t,x,y,w,h}]}
# in the screenshot's own pixel coordinates. "boost" is a greyscale, contrast-boosted, enlarged copy,
# which reads low-contrast screens (like the ASOP terminal) better. Nothing leaves the PC.
param([string]$Out, [string]$Image)
$ErrorActionPreference = 'Stop'

Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Dpi { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }
"@
[Dpi]::SetProcessDPIAware() | Out-Null
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

if (-not $Image) {
    $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
    $g.Dispose()
    $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
    $bmp.Dispose()
    $Image = $Out
}
$Image = (Resolve-Path $Image).Path

# contrast-boosted, enlarged copy (Windows OCR accepts at most 10000 px on a side)
$src = [System.Drawing.Image]::FromFile($Image)
$scale = [Math]::Min(2.0, 9800.0 / [Math]::Max($src.Width, $src.Height))
$bw = [int]($src.Width * $scale); $bh = [int]($src.Height * $scale)
$big = New-Object System.Drawing.Bitmap $bw, $bh
$g = [System.Drawing.Graphics]::FromImage($big)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$c = 2.2
$kr = [single](0.299 * $c); $kg = [single](0.587 * $c); $kb = [single](0.114 * $c); $t = [single](0.5 * (1 - $c))
$rows = [single[][]]@(
    [single[]]@($kr, $kr, $kr, 0, 0),
    [single[]]@($kg, $kg, $kg, 0, 0),
    [single[]]@($kb, $kb, $kb, 0, 0),
    [single[]]@(0, 0, 0, 1, 0),
    [single[]]@($t, $t, $t, 0, 1))
$m = New-Object System.Drawing.Imaging.ColorMatrix (, $rows)
$ia = New-Object System.Drawing.Imaging.ImageAttributes
$ia.SetColorMatrix($m)
$g.DrawImage($src, (New-Object System.Drawing.Rectangle 0, 0, $bw, $bh), 0, 0, $src.Width, $src.Height, [System.Drawing.GraphicsUnit]::Pixel, $ia)
$g.Dispose(); $src.Dispose()
$boostPath = [System.IO.Path]::ChangeExtension($Image, $null).TrimEnd('.') + '-boost.png'
$big.Save($boostPath, [System.Drawing.Imaging.ImageFormat]::Png)
$big.Dispose()

Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await($op, [Type]$type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if (-not $engine) { throw "Windows OCR is not available. Add an English language pack in Windows Settings > Time & language." }

function Read-Text([string]$path, [double]$k) {
    $file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $stream = Await ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $decoder = Await ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $bitmap = Await ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $result = Await ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
    $stream.Dispose()
    foreach ($l in $result.Lines) {
        $ws = foreach ($w in $l.Words) {
            $r = $w.BoundingRect
            [pscustomobject]@{ t = $w.Text; x = [int]($r.X / $k); y = [int]($r.Y / $k); w = [int]($r.Width / $k); h = [int]($r.Height / $k) }
        }
        $ws = @($ws)
        $x = ($ws | Measure-Object -Property x -Minimum).Minimum
        $y = ($ws | Measure-Object -Property y -Minimum).Minimum
        $x2 = ($ws | ForEach-Object { $_.x + $_.w } | Measure-Object -Maximum).Maximum
        $y2 = ($ws | ForEach-Object { $_.y + $_.h } | Measure-Object -Maximum).Maximum
        [pscustomobject]@{ t = $l.Text; x = [int]$x; y = [int]$y; w = [int]($x2 - $x); h = [int]($y2 - $y); words = $ws }
    }
}

$raw = @(Read-Text $Image 1.0)
$boost = @(Read-Text $boostPath $scale)
Remove-Item $boostPath -ErrorAction SilentlyContinue
$json = ConvertTo-Json -InputObject ([pscustomobject]@{ raw = $raw; boost = $boost }) -Depth 5 -Compress
# plain ASCII only: the Windows console code page garbles symbols the game shows, such as bullets and accents
[regex]::Replace($json, '[^\x20-\x7e]', { param($m) '\u{0:x4}' -f [int][char]$m.Value })
