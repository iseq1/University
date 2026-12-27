import 'package:flutter/foundation.dart';

import '../models/app_settings.dart';
import '../data/facades/file_facade.dart';

class SettingsController extends ChangeNotifier {
  final SettingsStore store;
  SettingsController(this.store);
  AppSettings _settings = const AppSettings();
  bool _busy = false, _ready = false, _disposed = false;
  String? _error;
  AppSettings get settings => _settings;
  bool get busy => _busy;
  bool get ready => _ready;
  String? get error => _error;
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
      _settings = await store.loadSettings();
      _ready = true;
    } catch (_) {
      _error = 'Не удалось прочитать настройки';
    } finally {
      _busy = false;
      _emit();
    }
  }

  Future<bool> save(AppSettings value) async {
    if (_busy || !_ready) {
      return false;
    }
    _busy = true;
    _error = null;
    _emit();
    try {
      final validated = AppSettings.fromJson(value.toJson());
      await store.saveSettings(validated);
      _settings = validated;
      return true;
    } catch (_) {
      _error = 'Не удалось сохранить настройки';
      return false;
    } finally {
      _busy = false;
      _emit();
    }
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
