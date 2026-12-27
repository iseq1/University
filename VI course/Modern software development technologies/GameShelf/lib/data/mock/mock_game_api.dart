import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';


class MockGameApi {
  final Future<String> Function() loadCatalog;
  final Duration delay;
  final bool failRequests;
  MockGameApi({
    Future<String> Function()? loadCatalog,
    this.delay = const Duration(milliseconds: 350),
    this.failRequests = false,
  }) : loadCatalog = loadCatalog ?? (() => rootBundle.loadString('assets/mock/games.json'));

  http.Client createClient() => MockClient(handle);

  http.Response _response(int status, Object body) => http.Response.bytes(
    utf8.encode(jsonEncode(body)),
    status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );

  http.Response _error(int status, String message) =>
      _response(status, {'error': message});

  Future<http.Response> handle(http.Request request) async {
    if (delay > Duration.zero) await Future<void>.delayed(delay);
    if (failRequests) {
      return _error(500, 'Имитация ошибки сервера');
    }
    if (request.method != 'GET') {
      return _error(400, 'Поддерживается только GET');
    }
    final uri = request.url;
    final path = uri.pathSegments;
    if (path.length < 2 || path.first != 'api') {
      return _error(404, 'Маршрут не найден');
    }
    if (path[1] != 'games' && path[1] != 'genres') {
      return _error(404, 'Маршрут не найден');
    }
    
    try {
      final games = (jsonDecode(await loadCatalog()) as List)
          .map((item) => Map<String, dynamic>.from(item as Map))
          .toList();
      final genres = games.map((g) => g['genre'] as String).toSet().toList()..sort();
      if (path.length == 2 && path[1] == 'genres') {
        if (uri.hasQuery) {
          return _error(400, 'Лишние параметры');
        }
        return _response(200, genres);
      }
      if (path[1] != 'games') {
        return _error(404, 'Маршрут не найден');
      }
      if (path.length == 3) {
        final id = int.tryParse(path[2]);
        if (id == null || id <= 0 || uri.hasQuery) {
          return _error(400, 'Некорректный ID или параметры');
        }
        for (final game in games) {
          if (game['id'] == id) {
            return _response(200, game);
          }
        }
        return _error(404, 'Игра не найдена');
      }
      if (path.length != 2) {
        return _error(404, 'Маршрут не найден');
      }
      final params = uri.queryParameters;
      if (params.keys.any((key) => key != 'search' && key != 'genre') ||
          uri.queryParametersAll.values.any((values) => values.length != 1)) {
        return _error(400, 'Некорректные параметры');
      }
      final search = (params['search'] ?? '').trim().toLowerCase();
      final genre = params['genre'];
      if (genre != null && !genres.contains(genre)) {
        return _error(400, 'Неизвестный жанр');
      }
      if (search.length > 200) {
        return _error(400, 'Слишком длинный запрос');
      }
      return _response(
        200,
        games
            .where(
              (g) =>
                  (g['title'] as String).toLowerCase().contains(search) &&
                  (genre == null || g['genre'] == genre),
            )
            .toList(),
      );
    } catch (_) {
      return _error(500, 'Не удалось прочитать каталог');
    }
  }
}
