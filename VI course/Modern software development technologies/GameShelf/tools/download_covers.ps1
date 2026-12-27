# Необязательно. Запуск из корня проекта; требуется интернет только для загрузки обложек.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$map = Get-Content (Join-Path $PSScriptRoot 'steam_ids.json') -Raw | ConvertFrom-Json
foreach ($entry in $map.PSObject.Properties) {
    $dest = Join-Path $root ('assets/images/' + $entry.Name)
    $tmp = "$dest.download"
    try {
        $url = "https://cdn.cloudflare.steamstatic.com/steam/apps/$($entry.Value)/library_600x900.jpg"
        Invoke-WebRequest -Uri $url -OutFile $tmp -TimeoutSec 20 -UseBasicParsing
        $bytes = [IO.File]::ReadAllBytes($tmp)
        if ($bytes.Length -lt 1000 -or $bytes[0] -ne 255 -or $bytes[1] -ne 216) { throw 'Not a JPEG' }
        Move-Item -LiteralPath $tmp -Destination $dest -Force
        Write-Host "OK $($entry.Name)"
    } catch { Write-Warning "Fallback kept for $($entry.Name): $_" }
    finally { if (Test-Path $tmp) { Remove-Item -LiteralPath $tmp -Force } }
}
