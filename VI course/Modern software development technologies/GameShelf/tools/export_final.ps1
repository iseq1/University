param([switch]$BuildApk)
$ErrorActionPreference = 'Stop'
if (!(Test-Path 'pubspec.yaml') -or !(Test-Path 'android')) { throw 'Run from project root' }
if ($BuildApk) {
  flutter build apk --release
  if ($LASTEXITCODE -ne 0) { throw 'Release build failed' }
}
$apk = 'build/app/outputs/flutter-apk/app-release.apk'
if (!(Test-Path $apk)) { throw 'Build release APK first: flutter build apk --release' }
$root = (Get-Location).Path
$stage = Join-Path ([IO.Path]::GetTempPath()) ('GameShelf_' + [guid]::NewGuid().ToString('N'))
$src = Join-Path $stage 'GameShelf'
New-Item -ItemType Directory -Force $src | Out-Null
try {
  foreach ($name in @('lib','assets','test','integration_test','design','docs','tools','pubspec.yaml','pubspec.lock','analysis_options.yaml','README.md','.gitignore','.metadata')) {
    if (Test-Path $name) { Copy-Item $name $src -Recurse -Force }
  }
  robocopy (Join-Path $root 'android') (Join-Path $src 'android') /E /XD .gradle .kotlin build /XF local.properties key.properties '*.jks' '*.keystore' '*.bak' | Out-Null
  if ($LASTEXITCODE -ge 8) { throw 'Android source copy failed' }
  Copy-Item $apk (Join-Path $stage 'GameShelf.apk')
  $dest = Join-Path $root 'GameShelf_FINAL.zip'
  Compress-Archive -Path (Join-Path $stage '*') -DestinationPath $dest -Force
  Write-Host "Created $dest"
} finally { Remove-Item $stage -Recurse -Force }
