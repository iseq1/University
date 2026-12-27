$ErrorActionPreference = 'Stop'
if (!(Test-Path 'pubspec.yaml') -or !(Test-Path 'android')) { throw 'Run from existing GameShelf project root' }
& "$PSScriptRoot/setup_v4.ps1"
flutter pub add path_provider
if ($LASTEXITCODE -ne 0) { throw 'path_provider dependency failed' }
flutter pub get
if ($LASTEXITCODE -ne 0) { throw 'pub get failed' }
