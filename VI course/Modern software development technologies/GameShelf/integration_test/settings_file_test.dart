import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path_provider/path_provider.dart';
import 'package:gameshelf/models/app_settings.dart';
import 'package:gameshelf/data/facades/file_facade.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('Файловое хранение Android', (tester) async {
    final root = await getApplicationDocumentsDirectory();
    final dir = await root.createTemp('settings_test_');
    try {
      final facade = FileFacade(directory: () async => dir);
      await facade.loadSettings();
      const settings = AppSettings(
        username: 'Тест',
        catalogView: CatalogView.grid,
        isDarkTheme: false,
      );
      await facade.saveSettings(settings);
      expect(await File('${dir.path}/settings.json').exists(), isTrue);
      expect(
        (await FileFacade(directory: () async => dir).loadSettings()).toJson(),
        settings.toJson(),
      );
    } finally {
      await dir.delete(recursive: true);
    }
  });
}
