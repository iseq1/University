import 'package:sqflite/sqflite.dart';

import '../../models/library_game.dart';
import '../../models/game_status.dart';
import '../database/app_database.dart';

abstract interface class LibraryStore {
  Future<List<LibraryGame>> getAll({
    GameStatus? status,
    LibrarySort sort = LibrarySort.newest,
  });
  Future<LibraryGame> insert(LibraryGame game);
  Future<void> update(LibraryGame game);
  Future<void> delete(int gameId);
}

class LibraryRepository implements LibraryStore {
  final AppDatabase database;
  LibraryRepository(this.database);
  @override
  Future<List<LibraryGame>> getAll({
    GameStatus? status,
    LibrarySort sort = LibrarySort.newest,
  }) async {
    final db = await database.database;
    final order = switch (sort) {
      LibrarySort.title => 'title COLLATE NOCASE ASC, game_id ASC',
      LibrarySort.newest => 'added_at DESC, id DESC',
      LibrarySort.playtime => 'playtime_minutes DESC, game_id ASC',
      LibrarySort.rating => 'personal_rating DESC, game_id ASC',
    };
    final rows = await db.query(
      'library_games',
      where: status == null ? null : 'status = ?',
      whereArgs: status == null ? null : [status.name],
      orderBy: order,
    );
    return rows.map(LibraryGame.fromMap).toList();
  }

  @override
  Future<LibraryGame> insert(LibraryGame game) async {
    final db = await database.database;
    final values = game.toMap()..remove('id');
    final id = await db.insert(
      'library_games',
      values,
      conflictAlgorithm: ConflictAlgorithm.abort,
    );
    return LibraryGame.fromMap({...values, 'id': id});
  }

  @override
  Future<void> update(LibraryGame game) async {
    final db = await database.database;
    final values = game.toMap()
      ..remove('id')
      ..remove('game_id')
      ..remove('added_at');
    final count = await db.update(
      'library_games',
      values,
      where: 'game_id = ?',
      whereArgs: [game.gameId],
    );
    if (count != 1) {
      throw StateError('Запись не найдена');
    }
  }

  @override
  Future<void> delete(int gameId) async {
    final db = await database.database;
    final count = await db.delete(
      'library_games',
      where: 'game_id = ?',
      whereArgs: [gameId],
    );
    if (count != 1) {
      throw StateError('Запись не найдена');
    }
  }
}
