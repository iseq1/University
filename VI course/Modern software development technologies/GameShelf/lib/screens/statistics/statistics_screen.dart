import 'package:material_ui/material_ui.dart';

import '../../controllers/library_controller.dart';
import '../../models/library_game.dart';
import '../../services/statistics_service.dart';
import '../../widgets/metric_card.dart';
import '../../widgets/section_title.dart';
import '../../widgets/empty_state.dart';
import '../../widgets/statistics_charts.dart';

class StatisticsScreen extends StatelessWidget {
  final LibraryController library;
  const StatisticsScreen({super.key, required this.library});

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: library,
    builder: (context, child) {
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
      final statistics = const StatisticsService().calculate(library.games);
      return ListView(
        padding: const EdgeInsets.all(20),
        children: [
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
                    value: '${statistics.totalGames}',
                    label: 'Всего игр',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: MetricCard(
                    value: formatPlaytimeHours(statistics.totalMinutes),
                    label: 'Игровое время',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 8),
          IntrinsicHeight(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: MetricCard(
                    value: statistics.averageRating?.toStringAsFixed(1) ?? '—',
                    label: 'Средняя оценка',
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: MetricCard(
                    value: statistics.completionLabel,
                    label: 'Завершено',
                  ),
                ),
              ],
            ),
          ),
          if (statistics.totalGames == 0) ...[
            const SizedBox(height: 12),
            const Card(
              child: EmptyState(
                icon: Icons.donut_large,
                title: 'Нет данных',
                message:
                    'Добавьте игры в библиотеку, чтобы увидеть статистику.',
              ),
            ),
          ] else ...[
            Padding(
              padding: const EdgeInsets.all(8),
              child: Text(
                'Оценено игр: ${statistics.ratedGames} из ${statistics.totalGames}',
              ),
            ),
            const SectionTitle('Статусы прохождения'),
            StatusDonut(statistics: statistics),
            const SectionTitle('Игровое время по жанрам'),
            GenreTimeChart(genres: statistics.genrePlaytime),
            const SectionTitle('Топ-5 игр по времени'),
            if (statistics.topGames.isEmpty)
              const Card(
                child: Padding(
                  padding: EdgeInsets.all(16),
                  child: Text('Укажите игровое время хотя бы для одной игры.'),
                ),
              ),
            for (final (index, game) in statistics.topGames.indexed)
              Card(
                margin: const EdgeInsets.only(bottom: 8),
                child: ListTile(
                  leading: Text(
                    '${index + 1}',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  title: Text(game.title),
                  subtitle: Text(game.genre),
                  trailing: Text(formatPlaytimeHours(game.playtimeMinutes)),
                ),
              ),
          ],
        ],
      );
    },
  );
}
