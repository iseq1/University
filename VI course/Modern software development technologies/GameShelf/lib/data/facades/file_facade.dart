import 'dart:convert';
import 'dart:io';

import 'package:path/path.dart' as p;
import 'package:path_provider/path_provider.dart';

import '../../models/app_settings.dart';

abstract interface class SettingsStore {
  Future<AppSettings> loadSettings();
  Future<void> saveSettings(AppSettings settings);
}

class FileFacade implements SettingsStore {
  final Future<Directory> Function() _directory;
  FileFacade({Future<Directory> Function()? directory})
    : _directory = directory ?? getApplicationDocumentsDirectory;

  Future<File> _file() async {
    final dir = await _directory();
    await dir.create(recursive: true);
    return File(p.join(dir.path, 'settings.json'));
  }

  @override
  Future<AppSettings> loadSettings() async {
    final file = await _file();
    if (await file.exists()) {
      final raw = await file.readAsString();
      try {
        final decoded = jsonDecode(raw);
        if (decoded is! Map<String, dynamic>) {
          throw const FormatException('Ожидается JSON-объект');
        }
        return AppSettings.fromJson(decoded);
      } on FormatException {
        // Повреждённые настройки сохраняем для диагностики.
        await file.copy('${file.path}.invalid');
      }
    }
    const defaults = AppSettings();
    await saveSettings(defaults);
    return defaults;
  }

  @override
  Future<void> saveSettings(AppSettings settings) async {
    final validated = AppSettings.fromJson(settings.toJson());
    final file = await _file();
    final temporary = File('${file.path}.tmp');
    await temporary.writeAsString(
      const JsonEncoder.withIndent('  ').convert(validated.toJson()),
      flush: true,
    );
    await temporary.rename(file.path);
  }
}
