import 'package:material_ui/material_ui.dart';

import '../../controllers/library_controller.dart';
import '../../models/game_status.dart';
import '../../models/library_game.dart';
import '../../services/statistics_service.dart';
import '../../widgets/section_title.dart';
import '../../widgets/metric_card.dart';
import '../../widgets/empty_state.dart';
import '../library/edit_library_screen.dart';

class HomeScreen extends StatelessWidget {
  final String username;
  final VoidCallback onOpenCatalog;
  final LibraryController library;
  const HomeScreen({
    super.key,
    required this.username,
    required this.onOpenCatalog,
    required this.library,
  });
  Widget _row(BuildContext context, LibraryGame game) => Card(
    margin: const EdgeInsets.only(bottom: 8),
    child: ListTile(
      leading: SizedBox(
        width: 42,
        height: 56,
        child: Image.asset(
          game.image,
          fit: BoxFit.cover,
          cacheWidth: (42 * MediaQuery.devicePixelRatioOf(context)).ceil(),
          errorBuilder: (_, _, _) => const Icon(Icons.sports_esports),
        ),
      ),
      title: Text(game.title),
      subtitle: Text(
        '${game.status.label} · ${formatPlaytimeHours(game.playtimeMinutes)}',
      ),
      trailing: const Icon(Icons.chevron_right),
      onTap: library.busy
          ? null
          : () async {
              final saved = await Navigator.push<bool>(
                context,
                MaterialPageRoute(
                  builder: (_) =>
                      EditLibraryScreen(game: game, library: library),
                ),
              );
              if (context.mounted && saved == true) {
                ScaffoldMessenger.of(context).showSnackBar(
                  const SnackBar(content: Text('Изменения сохранены')),
                );
              }
            },
    ),
  );
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: library,
    builder: (context, child) {
      final statistics = const StatisticsService().calculate(library.games);
      final active = library
          .filtered(GameStatus.playing, LibrarySort.newest)
          .take(3)
          .toList();
      final recent = library
          .filtered(null, LibrarySort.newest)
          .take(3)
          .toList();
      return ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(
            'Привет, $username!',
            style: Theme.of(context).textTheme.titleLarge
                ?.copyWith(fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 6),
          const Text('Твоя игровая коллекция'),
          const SizedBox(height: 20),
          if (!library.ready && library.busy) const LinearProgressIndicator(),
          if (library.error != null) ...[
            Text(library.error!),
            TextButton(onPressed: library.load, child: const Text('Повторить')),
          ],
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: MetricCard(
                    value: library.ready ? '${statistics.totalGames}' : '—',
                    label: 'Игры',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: MetricCard(
                    value: library.ready ? '${statistics.completedGames}' : '—',
                    label: 'Пройдены',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: MetricCard(
                    value: library.ready
                        ? formatPlaytimeHours(statistics.totalMinutes)
                        : '—',
                    label: 'Время',
                  ),
                ),
              ],
            ),
          ),
          if (library.ready && statistics.totalGames > 0) ...[
            const SectionTitle('Прогресс коллекции'),
            Card(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Пройдено ${statistics.completedGames} из ${statistics.totalGames} игр · ${statistics.completionLabel}',
                    ),
                    const SizedBox(height: 10),
                    LinearProgressIndicator(
                      value: statistics.completionPercent / 100,
                    ),
                    const SizedBox(height: 10),
                    Text(
                      'Средняя личная оценка: ${statistics.averageRating?.toStringAsFixed(1) ?? '—'}',
                    ),
                  ],
                ),
              ),
            ),
          ],
          if (library.ready) ...[
            const SectionTitle('В процессе'),
            if (active.isEmpty)
              const Card(
                child: EmptyState(
                  icon: Icons.play_circle_outline,
                  title: 'Нет активных игр',
                  message: 'Здесь появятся игры в процессе прохождения.',
                ),
              ),
            ...active.map((game) => _row(context, game)),
            const SectionTitle('Недавно добавлены'),
            if (recent.isEmpty)
              const Card(
                child: EmptyState(
                  icon: Icons.history,
                  title: 'Пока пусто',
                  message: 'Добавьте игры из каталога.',
                ),
              ),
            ...recent.map((game) => _row(context, game)),
          ],
          const SizedBox(height: 24),
          FilledButton(
            onPressed: onOpenCatalog,
            child: const Text('Открыть каталог'),
          ),
        ],
      );
    },
  );
}
