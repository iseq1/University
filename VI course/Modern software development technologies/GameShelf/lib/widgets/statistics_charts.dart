import 'dart:math' as math;

import 'package:material_ui/material_ui.dart';

import '../models/game_status.dart';
import '../models/library_game.dart';
import '../services/statistics_service.dart';

Color statusColor(GameStatus status) => switch (status) {
  GameStatus.planned => const Color(0xFFA99AFF),
  GameStatus.playing => const Color(0xFF6499DD),
  GameStatus.completed => const Color(0xFF68AC91),
  GameStatus.paused => const Color(0xFFD5A257),
  GameStatus.dropped => const Color(0xFFCE7787),
};

class StatusDonut extends StatelessWidget {
  final LibraryStatistics statistics;
  const StatusDonut({super.key, required this.statistics});

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        children: [
          SizedBox(
            width: 160,
            height: 160,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Positioned.fill(
                  child: CustomPaint(painter: _StatusPainter(statistics)),
                ),
                Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text(
                      '${statistics.totalGames}',
                      style: Theme.of(context).textTheme.headlineMedium,
                    ),
                    const Text('игр'),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          for (final status in GameStatus.values)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 4),
              child: Row(
                children: [
                  Container(
                    width: 12,
                    height: 12,
                    decoration: BoxDecoration(
                      color: statusColor(status),
                      borderRadius: BorderRadius.circular(3),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(child: Text(status.label)),
                  Text('${statistics.statusCounts[status] ?? 0}'),
                ],
              ),
            ),
        ],
      ),
    ),
  );
}

class _StatusPainter extends CustomPainter {
  final LibraryStatistics statistics;
  _StatusPainter(this.statistics);
  @override
  void paint(Canvas canvas, Size size) {
    if (statistics.totalGames == 0) {
      return;
    }
    const width = 20.0;
    final rect = Rect.fromCircle(
      center: size.center(Offset.zero),
      radius: (size.shortestSide - width) / 2,
    );
    var start = -math.pi / 2;
    for (final status in GameStatus.values) {
      final sweep =
          (statistics.statusCounts[status] ?? 0) /
          statistics.totalGames *
          2 *
          math.pi;
      if (sweep > 0) {
        final paint = Paint()
          ..color = statusColor(status)
          ..style = PaintingStyle.stroke
          ..strokeWidth = width;
        canvas.drawArc(rect, start, sweep, false, paint);
      }
      start += sweep;
    }
  }

  @override
  bool shouldRepaint(covariant _StatusPainter oldDelegate) =>
      oldDelegate.statistics != statistics;
}

class GenreTimeChart extends StatelessWidget {
  final List<GenrePlaytime> genres;
  const GenreTimeChart({super.key, required this.genres});
  @override
  Widget build(BuildContext context) {
    final maxMinutes = genres.fold<int>(
      0,
      (max, g) => math.max(max, g.minutes),
    );
    if (maxMinutes == 0) {
      return const Card(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Text('Игровое время ещё не указано.'),
        ),
      );
    }
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            for (final genre in genres)
              Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      children: [
                        Expanded(child: Text(genre.genre)),
                        const SizedBox(width: 8),
                        Text(formatPlaytimeHours(genre.minutes)),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Semantics(
                      label:
                          '${genre.genre}: ${formatPlaytimeHours(genre.minutes)}',
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(6),
                        child: LinearProgressIndicator(
                          value: genre.minutes / maxMinutes,
                          minHeight: 10,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
