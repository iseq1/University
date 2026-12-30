# Run from GameShelf project root. No Gradle/SDK changes.
$ErrorActionPreference = 'Stop'
$manifest = 'android/app/src/main/AndroidManifest.xml'
if (!(Test-Path 'pubspec.yaml') -or !(Test-Path $manifest)) { throw 'Run from existing GameShelf root' }
if (!(Test-Path 'android/app/src/main/res/drawable/gameshelf_icon.xml')) { throw 'Missing icon resource' }
[xml]$xml = Get-Content $manifest -Raw
$app = $xml.SelectSingleNode('/manifest/application')
if ($null -eq $app) { throw 'Application element not found' }
$ns = 'http://schemas.android.com/apk/res/android'
$backup = "$manifest.v7.bak"
if (!(Test-Path $backup)) { Copy-Item $manifest $backup }
$app.SetAttribute('label', $ns, 'GameShelf')
$app.SetAttribute('icon', $ns, '@drawable/gameshelf_icon')
if ($app.HasAttribute('roundIcon', $ns)) { $app.SetAttribute('roundIcon', $ns, '@drawable/gameshelf_icon') }
$xml.Save((Join-Path (Get-Location) $manifest))
flutter pub add 'flutter_localizations:{sdk: flutter}'
if ($LASTEXITCODE -ne 0) { throw 'Localization dependency failed' }
flutter pub get
if ($LASTEXITCODE -ne 0) { throw 'pub get failed' }
Write-Host 'V7 setup complete. Run tests before building.'
