import 'package:material_ui/material_ui.dart';

import '../../controllers/library_controller.dart';
import '../../models/library_game.dart';
import '../../models/game_status.dart';
import '../../widgets/empty_state.dart';
import 'edit_library_screen.dart';

class LibraryScreen extends StatefulWidget {
  final bool showCompleted;
  final VoidCallback onOpenCatalog;
  final LibraryController library;
  const LibraryScreen({
    super.key,
    required this.showCompleted,
    required this.onOpenCatalog,
    required this.library,
  });
  @override
  State<LibraryScreen> createState() => _LibraryScreenState();
}

class _LibraryScreenState extends State<LibraryScreen> {
  GameStatus? _status;
  LibrarySort _sort = LibrarySort.newest;
  Future<void> _edit(LibraryGame game) async {
    final saved = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => EditLibraryScreen(game: game, library: widget.library),
      ),
    );
    if (mounted && saved == true) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Изменения сохранены')));
    }
  }

  Future<void> _delete(LibraryGame game) async {
    final yes = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Удалить игру?'),
        content: Text(
          'Удалить ${game.title} из библиотеки? Игровое время и заметки будут потеряны.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Удалить'),
          ),
        ],
      ),
    );
    if (!mounted || yes != true) {
      return;
    }
    try {
      await widget.library.remove(game.gameId);
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('Игра удалена')));
      }
    } catch (_) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Не удалось удалить игру')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: widget.library,
    builder: (context, child) {
      final library = widget.library;
      if (!library.ready && library.busy) {
        return const Center(child: CircularProgressIndicator());
      }
      if (!library.ready) {
        return EmptyState(
          icon: Icons.error_outline,
          title: 'Ошибка библиотеки',
          message: library.error ?? 'Библиотека недоступна',
          actionLabel: 'Повторить',
          onAction: library.load,
        );
      }
      final games = library
          .filtered(_status, _sort)
          .where(
            (g) => widget.showCompleted || g.status != GameStatus.completed,
          )
          .toList();
      if (library.games.isEmpty) {
        return ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Card(
              child: EmptyState(
                icon: Icons.collections_bookmark_outlined,
                title: 'Библиотека пуста',
                message: 'Добавьте игры из каталога, чтобы вести коллекцию.',
                actionLabel: 'Открыть каталог',
                onAction: widget.onOpenCatalog,
              ),
            ),
          ],
        );
      }
      return Column(
        children: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: DropdownButton<String>(
                        key: const Key('library-filter'),
                        isExpanded: true,
                        value: _status?.name ?? '',
                        items: [
                          const DropdownMenuItem(
                            value: '',
                            child: Text('Все статусы'),
                          ),
                          ...GameStatus.values.map(
                            (s) => DropdownMenuItem(
                              value: s.name,
                              child: Text(s.label),
                            ),
                          ),
                        ],
                        onChanged: (v) => setState(
                          () => _status = v == null || v.isEmpty
                              ? null
                              : GameStatus.values.byName(v),
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: DropdownButton<LibrarySort>(
                        key: const Key('library-sort'),
                        isExpanded: true,
                        value: _sort,
                        items: const [
                          DropdownMenuItem(
                            value: LibrarySort.newest,
                            child: Text('По добавлению'),
                          ),
                          DropdownMenuItem(
                            value: LibrarySort.title,
                            child: Text('По названию'),
                          ),
                          DropdownMenuItem(
                            value: LibrarySort.playtime,
                            child: Text('По времени'),
                          ),
                          DropdownMenuItem(
                            value: LibrarySort.rating,
                            child: Text('По оценке'),
                          ),
                        ],
                        onChanged: (v) {
                          if (v != null) {
                            setState(() => _sort = v);
                          }
                        },
                      ),
                    ),
                  ],
                ),
                Text('Найдено: ${games.length}'),
                if (library.busy) const LinearProgressIndicator(),
              ],
            ),
          ),
          Expanded(
            child: games.isEmpty
                ? const EmptyState(
                    icon: Icons.search_off,
                    title: 'Нет игр',
                    message: 'Измените фильтр или настройки отображения.',
                  )
                : ListView.separated(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    itemCount: games.length,
                    separatorBuilder: (_, _) => const SizedBox(height: 8),
                    itemBuilder: (context, index) {
                      final game = games[index];
                      return Card(
                        child: ListTile(
                          contentPadding: const EdgeInsets.all(10),
                          onTap: library.busy ? null : () => _edit(game),
                          leading: SizedBox(
                            width: 54,
                            height: 72,
                            child: ClipRRect(
                              borderRadius: BorderRadius.circular(8),
                              child: Image.asset(
                                game.image,
                                fit: BoxFit.cover,
                                cacheWidth:
                                    (54 *
                                            MediaQuery.devicePixelRatioOf(
                                              context,
                                            ))
                                        .ceil(),
                                errorBuilder: (_, _, _) =>
                                    const Icon(Icons.sports_esports),
                              ),
                            ),
                          ),
                          title: Text(game.title),
                          subtitle: Text(
                            '${game.status.label}\n${formatPlaytime(game.playtimeMinutes)} · ${game.personalRating == null ? 'Без оценки' : '${game.personalRating}/10'}',
                          ),
                          isThreeLine: true,
                          trailing: IconButton(
                            tooltip: 'Удалить ${game.title}',
                            onPressed: library.busy
                                ? null
                                : () => _delete(game),
                            icon: const Icon(Icons.delete_outline),
                          ),
                        ),
                      );
                    },
                  ),
          ),
        ],
      );
    },
  );
}
