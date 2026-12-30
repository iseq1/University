import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';
import 'package:gameshelf/data/database/app_database.dart';
import 'package:gameshelf/data/repositories/library_repository.dart';
import 'package:gameshelf/models/library_game.dart';
import 'package:gameshelf/models/game_status.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('Реальная SQLite: CRUD, ограничения и повторное открытие', (
    tester,
  ) async {
    final path = p.join(
      await getDatabasesPath(),
      'gameshelf_test_${DateTime.now().microsecondsSinceEpoch}.db',
    );
    final database = AppDatabase(databasePath: path);
    final repository = LibraryRepository(database);
    addTearDown(() async {
      await database.close();
      await deleteDatabase(path);
    });
    LibraryGame sample(int id) => LibraryGame(
      gameId: id,
      title: 'Game $id',
      genre: 'RPG',
      image: 'assets/images/game_01.jpg',
      status: GameStatus.planned,
      playtimeMinutes: 0,
      addedAt: DateTime.utc(2026),
      updatedAt: DateTime.utc(2026),
    );
    expect(await repository.getAll(), isEmpty);
    final saved = await repository.insert(sample(1));
    expect(saved.id, isNotNull);
    await expectLater(
      repository.insert(sample(1)),
      throwsA(isA<DatabaseException>()),
    );
    await repository.insert(sample(2));
    await repository.update(
      saved.edited(
        status: GameStatus.completed,
        playtimeMinutes: 130,
        personalRating: 9,
        notes: 'SQLite',
      ),
    );
    expect(
      (await repository.getAll(status: GameStatus.completed)).single.notes,
      'SQLite',
    );
    expect(
      (await repository.getAll(sort: LibrarySort.playtime)).first.gameId,
      1,
    );
    final raw = await database.database;
    await expectLater(
      raw.update(
        'library_games',
        {'personal_rating': 11},
        where: 'game_id = ?',
        whereArgs: [1],
      ),
      throwsA(isA<DatabaseException>()),
    );
    await expectLater(
      raw.update(
        'library_games',
        {'playtime_minutes': -1},
        where: 'game_id = ?',
        whereArgs: [1],
      ),
      throwsA(isA<DatabaseException>()),
    );
    await database.close();
    expect(
      (await repository.getAll(status: GameStatus.completed))
          .single
          .playtimeMinutes,
      130,
    );
    await repository.delete(1);
    expect((await repository.getAll()).single.gameId, 2);
    await repository.delete(2);
    expect(await repository.getAll(), isEmpty);
  });
}
