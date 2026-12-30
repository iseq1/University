import 'package:material_ui/material_ui.dart';

import '../../data/facades/network_facade.dart';
import '../../models/game.dart';
import '../../controllers/library_controller.dart';
import '../../models/library_game.dart';
import '../library/edit_library_screen.dart';
import '../../widgets/game_card.dart';
import '../../widgets/section_title.dart';

class GameDetailsScreen extends StatefulWidget {
  final Game game;
  final NetworkFacade network;
  final LibraryController library;
  const GameDetailsScreen({
    super.key,
    required this.game,
    required this.network,
    required this.library,
  });
  @override
  State<GameDetailsScreen> createState() => _GameDetailsScreenState();
}

class _GameDetailsScreenState extends State<GameDetailsScreen> {
  late Future<Game> _details = widget.network.getGameById(widget.game.id);
  Future<void> _edit(Game game) async {
    final existing = widget.library.find(game.id);
    final saved = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => EditLibraryScreen(
          game: existing ?? LibraryGame.fromGame(game),
          library: widget.library,
          isNew: existing == null,
        ),
      ),
    );
    if (mounted && saved == true) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            existing == null
                ? 'Игра добавлена в библиотеку'
                : 'Изменения сохранены',
          ),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Карточка игры')),
    body: SafeArea(
      child: FutureBuilder<Game>(
        future: _details,
        builder: (context, snapshot) {
          final game = snapshot.data ?? widget.game;
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              if (snapshot.connectionState == ConnectionState.waiting)
                const LinearProgressIndicator(),
              if (snapshot.hasError) ...[
                const Text('Не удалось обновить карточку игры'),
                TextButton(
                  onPressed: () => setState(
                    () => _details = widget.network.getGameById(widget.game.id),
                  ),
                  child: const Text('Повторить'),
                ),
              ],
              Center(
                child: SizedBox(
                  width: 180,
                  height: 270,
                  child: GameCover(game: game),
                ),
              ),
              SectionTitle(game.title),
              Text('${game.genre} · ${game.releaseYear}'),
              const SectionTitle('Разработчик'),
              Text(game.developer),
              const SectionTitle('Условная оценка каталога'),
              Text('${game.rating.toStringAsFixed(1)} / 10'),
              const SectionTitle('Платформы'),
              Wrap(
                spacing: 8,
                runSpacing: 4,
                children: game.platforms
                    .map((platform) => Chip(label: Text(platform)))
                    .toList(),
              ),
              const SectionTitle('Описание'),
              Text(game.description),
              const SizedBox(height: 20),
              ListenableBuilder(
                listenable: widget.library,
                builder: (context, child) {
                  final existing = widget.library.find(game.id);
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (existing != null) ...[
                        Text('В библиотеке · ${existing.status.label}'),
                        Text(formatPlaytime(existing.playtimeMinutes)),
                        if (existing.personalRating != null)
                          Text('Личная оценка: ${existing.personalRating}/10'),
                        if (existing.notes != null)
                          Text('Заметки: ${existing.notes}'),
                        const SizedBox(height: 8),
                      ],
                      if (widget.library.error != null)
                        Text(widget.library.error!),
                      FilledButton(
                        key: const Key('library-action'),
                        onPressed: !widget.library.ready || widget.library.busy
                            ? null
                            : () => _edit(game),
                        child: Text(
                          existing == null
                              ? 'Добавить в библиотеку'
                              : 'Редактировать запись',
                        ),
                      ),
                      if (!widget.library.ready && !widget.library.busy)
                        TextButton(
                          onPressed: widget.library.load,
                          child: const Text('Повторить загрузку библиотеки'),
                        ),
                    ],
                  );
                },
              ),
              const SizedBox(height: 12),
              FilledButton(
                onPressed: () => Navigator.pop(context, game.title),
                child: const Text('Вернуться в каталог'),
              ),
            ],
          );
        },
      ),
    ),
  );
}
