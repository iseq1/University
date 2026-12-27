import 'game.dart';
import 'game_status.dart';

class LibraryGame {
  final int? id;
  final int gameId;
  final String title, genre, image;
  final GameStatus status;
  final int playtimeMinutes;
  final int? personalRating;
  final String? notes;
  final DateTime addedAt, updatedAt;

  LibraryGame({
    this.id,
    required this.gameId,
    required this.title,
    required this.genre,
    required this.image,
    required this.status,
    required this.playtimeMinutes,
    this.personalRating,
    this.notes,
    required this.addedAt,
    required this.updatedAt,
  }) {
    if (gameId <= 0 ||
        title.trim().isEmpty ||
        genre.trim().isEmpty ||
        playtimeMinutes < 0 ||
        playtimeMinutes > 60000000 ||
        (personalRating != null &&
            (personalRating! < 1 || personalRating! > 10)) ||
        (notes?.length ?? 0) > 2000) {
      throw ArgumentError('Некорректные параметры записи');
    }
  }
  factory LibraryGame.fromGame(Game game) {
    final now = DateTime.now().toUtc();
    return LibraryGame(
      gameId: game.id,
      title: game.title,
      genre: game.genre,
      image: game.image,
      status: GameStatus.planned,
      playtimeMinutes: 0,
      addedAt: now,
      updatedAt: now,
    );
  }
  factory LibraryGame.fromMap(Map<String, Object?> map) => LibraryGame(
    id: map['id'] as int?,
    gameId: map['game_id'] as int,
    title: map['title'] as String,
    genre: map['genre'] as String,
    image: map['image'] as String,
    status: GameStatus.values.byName(map['status'] as String),
    playtimeMinutes: map['playtime_minutes'] as int,
    personalRating: map['personal_rating'] as int?,
    notes: map['notes'] as String?,
    addedAt: DateTime.parse(map['added_at'] as String),
    updatedAt: DateTime.parse(map['updated_at'] as String),
  );
  Map<String, Object?> toMap() => {
    'id': ?id,
    'game_id': gameId,
    'title': title,
    'genre': genre,
    'image': image,
    'status': status.name,
    'playtime_minutes': playtimeMinutes,
    'personal_rating': personalRating,
    'notes': notes,
    'added_at': addedAt.toUtc().toIso8601String(),
    'updated_at': updatedAt.toUtc().toIso8601String(),
  };
  LibraryGame edited({
    required GameStatus status,
    required int playtimeMinutes,
    required int? personalRating,
    required String? notes,
  }) => LibraryGame(
    id: id,
    gameId: gameId,
    title: title,
    genre: genre,
    image: image,
    status: status,
    playtimeMinutes: playtimeMinutes,
    personalRating: personalRating,
    notes: notes,
    addedAt: addedAt,
    updatedAt: DateTime.now().toUtc(),
  );
}

String formatPlaytime(int minutes) => '${minutes ~/ 60} ч ${minutes % 60} мин';

/// Compact display in hours; calculations and storage remain in minutes.
String formatPlaytimeHours(int minutes) {
  final hours = (minutes / 60).toStringAsFixed(2);
  final compact = hours.replaceFirst(RegExp(r'\.?0+$'), '');
  return '${compact.replaceAll('.', ',')} ч';
}

enum LibrarySort { title, newest, playtime, rating }
