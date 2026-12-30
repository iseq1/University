import '../models/game_status.dart';
import '../models/library_game.dart';

class GenrePlaytime {
  final String genre;
  final int minutes;
  const GenrePlaytime(this.genre, this.minutes);
}

class LibraryStatistics {
  final int totalGames;
  final int totalMinutes;
  final int ratedGames;
  final double? averageRating;
  final double completionPercent;
  final Map<GameStatus, int> statusCounts;
  final List<GenrePlaytime> genrePlaytime;
  final List<LibraryGame> topGames;

  LibraryStatistics({
    required this.totalGames,
    required this.totalMinutes,
    required this.ratedGames,
    required this.averageRating,
    required this.completionPercent,
    required Map<GameStatus, int> statusCounts,
    required List<GenrePlaytime> genrePlaytime,
    required List<LibraryGame> topGames,
  }) : statusCounts = Map.unmodifiable(statusCounts),
       genrePlaytime = List.unmodifiable(genrePlaytime),
       topGames = List.unmodifiable(topGames);

  int get completedGames => statusCounts[GameStatus.completed] ?? 0;
  String get completionLabel {
    final value = completionPercent.toStringAsFixed(1);
    return '${value.endsWith('.0') ? value.substring(0, value.length - 2) : value}%';
  }
}


class StatisticsService {
  const StatisticsService();

  LibraryStatistics calculate(Iterable<LibraryGame> games) {
    final counts = {for (final status in GameStatus.values) status: 0};
    final genres = <String, int>{};
    final played = <LibraryGame>[];
    var total = 0, minutes = 0, ratingSum = 0, rated = 0;
    for (final game in games) {
      total++;
      minutes += game.playtimeMinutes;
      counts.update(game.status, (n) => n + 1);
      genres.update(
        game.genre,
        (n) => n + game.playtimeMinutes,
        ifAbsent: () => game.playtimeMinutes,
      );
      final rating = game.personalRating;
      if (rating != null) {
        ratingSum += rating;
        rated++;
      }
      if (game.playtimeMinutes > 0) {
        played.add(game);
      }
    }
    final genreRows =
        genres.entries.map((e) => GenrePlaytime(e.key, e.value)).toList()
          ..sort((a, b) {
            final cmp = b.minutes.compareTo(a.minutes);
            return cmp != 0 ? cmp : a.genre.compareTo(b.genre);
          });
    played.sort((a, b) {
      final cmp = b.playtimeMinutes.compareTo(a.playtimeMinutes);
      if (cmp != 0) {
        return cmp;
      }
      final title = a.title.toLowerCase().compareTo(b.title.toLowerCase());
      return title != 0 ? title : a.gameId.compareTo(b.gameId);
    });
    return LibraryStatistics(
      totalGames: total,
      totalMinutes: minutes,
      ratedGames: rated,
      averageRating: rated == 0 ? null : ratingSum / rated,
      completionPercent: total == 0
          ? 0.0
          : counts[GameStatus.completed]! / total * 100,
      statusCounts: counts,
      genrePlaytime: genreRows,
      topGames: played.take(5).toList(),
    );
  }
}
