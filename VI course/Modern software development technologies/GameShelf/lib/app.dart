import 'package:material_ui/material_ui.dart';

import 'core/theme/app_theme.dart';
import 'controllers/settings_controller.dart';
import 'data/facades/file_facade.dart';
import 'screens/app_shell.dart';
import 'controllers/library_controller.dart';
import 'data/database/app_database.dart';
import 'data/repositories/library_repository.dart';
import 'data/facades/network_facade.dart';
import 'data/mock/mock_game_api.dart';

class GameShelfApp extends StatefulWidget {
  final NetworkFacade? network;
  final LibraryStore? libraryStore;
  final SettingsStore? settingsStore;
  const GameShelfApp({
    super.key,
    this.network,
    this.libraryStore,
    this.settingsStore,
  });

  @override
  State<GameShelfApp> createState() => _GameShelfAppState();
}

class _GameShelfAppState extends State<GameShelfApp> {
  late final SettingsController _settings;
  late final NetworkFacade _network = widget.network ?? NetworkFacade(MockGameApi().createClient());
  late final AppDatabase _database = AppDatabase();
  late final LibraryController _library;
  
  @override
  void initState() {
    super.initState();

    _library = LibraryController(
      widget.libraryStore ?? LibraryRepository(_database),
    );
    _library.load();

    _settings = SettingsController(
      widget.settingsStore ?? FileFacade()
    );
    _settings.load();

  }

  @override
  void dispose() {
    if (widget.network == null) {
      _network.close();
    }
    _library.dispose();
    _settings.dispose();
    
    if (widget.libraryStore == null) {
      _database.close();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: _settings,
    builder: (context, child) => MaterialApp(
      title: 'GameShelf',
      debugShowCheckedModeBanner: false,
      locale: const Locale('ru'),
      supportedLocales: const [Locale('ru'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      theme: AppTheme.light,
      darkTheme: AppTheme.dark,
      themeMode: _settings.settings.isDarkTheme
          ? ThemeMode.dark
          : ThemeMode.light,
      home: AppShell(network: _network, library: _library, settings: _settings),
    ),
  );
}
