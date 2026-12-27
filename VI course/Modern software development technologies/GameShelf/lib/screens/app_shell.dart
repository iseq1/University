import 'package:material_ui/material_ui.dart';

import 'home/home_screen.dart';
import '../controllers/settings_controller.dart';
import '../controllers/library_controller.dart';
import '../data/facades/network_facade.dart';
import 'catalog/catalog_screen.dart';
import 'library/library_screen.dart';
import 'statistics/statistics_screen.dart';
import 'settings/settings_screen.dart';

class AppShell extends StatefulWidget {
  final NetworkFacade network;
  final LibraryController library;
  final SettingsController settings;
  const AppShell({
    super.key,
    required this.network,
    required this.library,
    required this.settings,
  });
  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _index = 0;
  void _select(int index) => setState(() => _index = index);
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.settings,
    builder: (context, child) => Scaffold(
      appBar: AppBar(
        title: Text(
          [
            'GameShelf',
            'Каталог',
            'Мои игры',
            'Статистика',
            'Настройки',
          ][_index],
        ),
      ),
      body: SafeArea(
        top: false,
        child: IndexedStack(
          index: _index,
          children: [
            HomeScreen(
              username: widget.settings.settings.username,
              library: widget.library,
              onOpenCatalog: () => _select(1),
            ),
            CatalogScreen(
              network: widget.network,
              library: widget.library,
              settings: widget.settings.settings,
            ),
            LibraryScreen(
              showCompleted: widget.settings.settings.showCompleted,
              library: widget.library,
              onOpenCatalog: () => _select(1),
            ),
            StatisticsScreen(library: widget.library),
            SettingsScreen(controller: widget.settings),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: _select,
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home),
            label: 'Главная',
          ),
          NavigationDestination(
            icon: Icon(Icons.grid_view_outlined),
            selectedIcon: Icon(Icons.grid_view),
            label: 'Каталог',
          ),
          NavigationDestination(
            icon: Icon(Icons.collections_bookmark_outlined),
            selectedIcon: Icon(Icons.collections_bookmark),
            label: 'Мои игры',
          ),
          NavigationDestination(
            icon: Icon(Icons.bar_chart_outlined),
            label: 'Статистика',
          ),
          NavigationDestination(
            icon: Icon(Icons.settings_outlined),
            selectedIcon: Icon(Icons.settings),
            label: 'Настройки',
          ),
        ],
      ),
    ),
  );
}
