# GameShelf

Android-приложение для ведения персональной библиотеки компьютерных игр. Русский интерфейс, светлая и тёмная темы, автономная работа.

## Возможности
- Каталог из 24 игр: поиск, жанры, сортировка, список/сетка, подробная карточка.
- Личная библиотека: добавление, редактирование, удаление, пять статусов, время, оценка и заметки.
- Аналитика: количество игр, время, средняя оценка, доля завершённых, распределение по статусам, время по жанрам, топ-5.
- Настройки имени, темы, вида каталога, сортировки и видимости завершённых игр.

## Стек и архитектура
Flutter 3.50.3 / Dart 3.14.3 (окружение разработки), Material UI, http/MockClient, sqflite, path, path_provider, dart:io, dart:convert. ChangeNotifier и ListenableBuilder для состояния; Navigator для маршрутов. Каталог читается через NetworkFacade и Fake HTTP API, библиотека через LibraryRepository и SQLite, настройки через FileFacade и settings.json. Все изображения локальные; оценки каталога условные. Время хранится в минутах и отображается в аналитике в часах.

## Запуск (Windows, существующий проект)
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\setup_v7.ps1
flutter pub get
dart format lib test integration_test
flutter analyze
flutter test
flutter run -d emulator-5554
```
Если на эмуляторе снова проблемы с Impeller, временно используй `--no-enable-impeller` для debug; не включай постоянный opt-out в релизе. Для чистого исходного проекта с отсутствующими зависимостями сначала `tools/setup_v5.ps1`.

## Проверки и сборка
```powershell
flutter test integration_test -d emulator-5554
flutter build apk --release
powershell -ExecutionPolicy Bypass -File .\tools\export_final.ps1
```
Перед интеграционными тестами остановить flutter run. APK: `build/app/outputs/flutter-apk/app-release.apk`. Для учебной демонстрации допустима стандартная debug-подпись шаблона, если Gradle настроен на неё; это не production-подпись для публикации. При установке APK на другом телефоне библиотека создаётся пустой.

## Документы
- `docs/final_guide.md`: архитектура, требования, демонстрация, проверка и ограничения.
- `docs/schema.sql`, `docs/settings.example.json`: структура хранения.
- `design/`: предварительные макеты PNG/SVG (не скриншоты финального APK).
- `docs/v*_guide.md`: история разработки.

Результаты пользователя перед V7: analyze без замечаний, 55 обычных тестов прошли; после изменений V7 необходим повторный запуск. APK в пакете обновления отсутствует.
