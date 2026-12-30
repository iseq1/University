# Запуск из корня GameShelf после распаковки архива.
$ErrorActionPreference = 'Stop'
if (!(Test-Path 'pubspec.yaml') -or !(Test-Path 'android')) { throw 'Run from existing Flutter project root' }
flutter pub add 'http:^1.6.0'
if ($LASTEXITCODE -ne 0) { throw 'http dependency failed' }
# material_ui уже установлен на V2. Если нет — добавляем.
$text = [IO.File]::ReadAllText((Join-Path (Get-Location) 'pubspec.yaml'))
if ($text -notmatch '(?m)^  material_ui\s*:') {
    flutter pub add material_ui
    if ($LASTEXITCODE -ne 0) { throw 'material_ui dependency failed' }
}
$text = [IO.File]::ReadAllText((Join-Path (Get-Location) 'pubspec.yaml'))
$missing = @()
foreach ($path in @('assets/mock/', 'assets/images/')) {
    if ($text -notmatch ('(?m)^\s*-\s+' + [regex]::Escape($path) + '\s*$')) { $missing += $path }
}
if ($missing.Count -gt 0) {
    $block = ($missing | ForEach-Object { "    - $_" }) -join "`n"
    $assetsPattern = [regex]'(?m)^  assets:[ \t]*\r?$'
    $flutterPattern = [regex]'(?m)^flutter:[ \t]*\r?$'
    if ($assetsPattern.IsMatch($text)) {
        $text = $assetsPattern.Replace($text, "  assets:`n$block", 1)
    } elseif ($flutterPattern.IsMatch($text)) {
        $text = $flutterPattern.Replace($text, "flutter:`n  assets:`n$block", 1)
    } else { throw 'Add asset declarations manually under flutter:' }
    [IO.File]::WriteAllText((Join-Path (Get-Location) 'pubspec.yaml'), $text, (New-Object System.Text.UTF8Encoding($false)))
}
if (Test-Path 'lib/models/game_preview.dart') { Remove-Item 'lib/models/game_preview.dart' }
flutter pub get
if ($LASTEXITCODE -ne 0) { throw 'pub get failed' }
