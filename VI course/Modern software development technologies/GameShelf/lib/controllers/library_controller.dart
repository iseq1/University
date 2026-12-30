import 'package:flutter/foundation.dart';

import '../data/repositories/library_repository.dart';
import '../models/library_game.dart';
import '../models/game_status.dart';

class LibraryController extends ChangeNotifier {
  final LibraryStore store;
  LibraryController(this.store);
  List<LibraryGame> _games = [];
  bool _busy = false, _ready = false, _disposed = false;
  String? _error;
  List<LibraryGame> get games => List.unmodifiable(_games);
  bool get busy => _busy;
  bool get ready => _ready;
  String? get error => _error;
  LibraryGame? find(int id) {
    for (final game in _games) {
      if (game.gameId == id) {
        return game;
      }
    }
    return null;
  }

  List<LibraryGame> filtered(GameStatus? status, LibrarySort sort) {
    final list = _games
        .where((g) => status == null || g.status == status)
        .toList();
    list.sort((a, b) {
      final value = switch (sort) {
        LibrarySort.title => a.title.toLowerCase().compareTo(
          b.title.toLowerCase(),
        ),
        LibrarySort.newest => b.addedAt.compareTo(a.addedAt),
        LibrarySort.playtime => b.playtimeMinutes.compareTo(a.playtimeMinutes),
        LibrarySort.rating => (b.personalRating ?? 0).compareTo(
          a.personalRating ?? 0,
        ),
      };
      return value == 0 ? a.gameId.compareTo(b.gameId) : value;
    });
    return list;
  }

  void _emit() {
    if (!_disposed) {
      notifyListeners();
    }
  }

  Future<void> load() async {
    if (_busy) {
      return;
    }
    _busy = true;
    _error = null;
    _emit();
    try {
      _games = await store.getAll();
      _ready = true;
    } catch (_) {
      _error = 'Не удалось прочитать библиотеку';
    } finally {
      _busy = false;
      _emit();
    }
  }

  Future<void> _mutate(Future<void> Function() action) async {
    if (_busy || !_ready) {
      throw StateError('Библиотека недоступна или занята');
    }
    _busy = true;
    _emit();
    try {
      await action();
    } finally {
      _busy = false;
      _emit();
    }
  }

  Future<void> add(LibraryGame game) => _mutate(() async {
    if (find(game.gameId) != null) {
      throw StateError('Игра уже добавлена');
    }
    final saved = await store.insert(game);
    _games = [..._games, saved];
  });

  Future<void> update(LibraryGame game) => _mutate(() async {
    await store.update(game);
    _games = _games.map((g) => g.gameId == game.gameId ? game : g).toList();
  });

  Future<void> remove(int gameId) => _mutate(() async {
    await store.delete(gameId);
    _games = _games.where((g) => g.gameId != gameId).toList();
  });
  
  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
