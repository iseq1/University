# Run from the existing GameShelf root. Keeps Android configuration and downloaded covers.
$ErrorActionPreference = 'Stop'
if (!(Test-Path 'pubspec.yaml') -or !(Test-Path 'android')) { throw 'Run from existing Flutter project root' }
New-Item -ItemType Directory -Force 'assets/images' | Out-Null
foreach ($file in Get-ChildItem 'tools/cover_fallback' -File -Filter '*.jpg') {
    $target = Join-Path 'assets/images' $file.Name
    if (!(Test-Path $target)) { Copy-Item $file.FullName $target }
}
# V3 dependencies and asset declarations are already configured for an existing V3 installation.
$text = [IO.File]::ReadAllText((Join-Path (Get-Location) 'pubspec.yaml'))
if ($text -notmatch '(?m)^  http\s*:' -or $text -notmatch '(?m)^  material_ui\s*:' -or $text -notmatch '(?m)^\s*-\s+assets/mock/\s*$' -or $text -notmatch '(?m)^\s*-\s+assets/images/\s*$') {
    & "$PSScriptRoot/setup_v3.ps1"
}
flutter pub add sqflite path
if ($LASTEXITCODE -ne 0) { throw 'SQLite dependencies failed' }
flutter pub add 'dev:integration_test:{sdk: flutter}'
if ($LASTEXITCODE -ne 0) { throw 'integration_test dependency failed' }
flutter pub get
if ($LASTEXITCODE -ne 0) { throw 'pub get failed' }
