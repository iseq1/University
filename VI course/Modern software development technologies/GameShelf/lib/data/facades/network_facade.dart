import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../../models/game.dart';

class NetworkException implements Exception {
  final String message;
  final int? statusCode;
  const NetworkException(this.message, {this.statusCode});
  @override
  String toString() =>
      statusCode == null ? message : 'HTTP $statusCode: $message';
}


class NetworkFacade {
  final http.Client _client;
  final Uri _baseUrl;
  final Duration timeout;
  NetworkFacade(
    http.Client client, {
    Uri? baseUrl,
    this.timeout = const Duration(seconds: 5),
  }) : _client = client,
       _baseUrl = baseUrl ?? Uri.parse('https://gameshelf.invalid/');

  Future<T> _get<T>(
    String path,
    T Function(Object? json) decode, {
    Map<String, String>? query,
  }) async {
    final uri = _baseUrl.resolve(path).replace(queryParameters: query);
    try {
      final response = await _client.get(uri, headers: {'accept': 'application/json'}).timeout(timeout);

      if (response.statusCode != 200) {
        String message = 'Ошибка получения данных';
        try {
          final body = jsonDecode(utf8.decode(response.bodyBytes));
          if (body is Map && body['error'] is String) {
            message = body['error'] as String;
          }
        } on FormatException {
          /* Ответ об ошибке может не быть JSON. */
        }
        throw NetworkException(message, statusCode: response.statusCode);
      }
      return decode(jsonDecode(utf8.decode(response.bodyBytes)));
    } on NetworkException {
      rethrow;
    } on TimeoutException {
      throw const NetworkException('Превышено время ожидания');
    } on http.ClientException {
      throw const NetworkException('Ошибка HTTP-клиента');
    } on FormatException {
      throw const NetworkException('Некорректный JSON или данные');
    } on TypeError {
      throw const NetworkException('Некорректная структура ответа');
    }
  }

  Future<List<Game>> getGames({String? search, String? genre}) => _get(
    '/api/games',
    (json) => (json as List)
        .map((g) => Game.fromJson(g as Map<String, dynamic>))
        .toList(),
    query: {
      if (search != null && search.trim().isNotEmpty) 'search': search.trim(),
      'genre': ?genre,
    },
  );

  Future<Game> getGameById(int id) => _get(
    '/api/games/$id',
    (json) => Game.fromJson(json as Map<String, dynamic>),
  );

  Future<List<String>> getGenres() =>
      _get('/api/genres', (json) => List<String>.from(json as List));
      
  void close() => _client.close();
}
