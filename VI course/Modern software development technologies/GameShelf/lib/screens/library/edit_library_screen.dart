import 'package:material_ui/material_ui.dart';

import '../../controllers/library_controller.dart';
import '../../models/library_game.dart';
import '../../models/game_status.dart';

class EditLibraryScreen extends StatefulWidget {
  final LibraryGame game;
  final LibraryController library;
  final bool isNew;
  const EditLibraryScreen({
    super.key,
    required this.game,
    required this.library,
    this.isNew = false,
  });
  @override
  State<EditLibraryScreen> createState() => _EditLibraryScreenState();
}

class _EditLibraryScreenState extends State<EditLibraryScreen> {
  final _form = GlobalKey<FormState>();
  late GameStatus _status = widget.game.status;
  late int _rating = widget.game.personalRating ?? 0;
  late final _hours = TextEditingController(
    text: '${widget.game.playtimeMinutes ~/ 60}',
  );
  late final _minutes = TextEditingController(
    text: '${widget.game.playtimeMinutes % 60}',
  );
  late final _notes = TextEditingController(text: widget.game.notes ?? '');
  bool _saving = false;
  String? _error;
  @override
  void dispose() {
    _hours.dispose();
    _minutes.dispose();
    _notes.dispose();
    super.dispose();
  }

  String? _number(String? text, int max) {
    final n = int.tryParse(text?.trim() ?? '');
    return n == null || n < 0 || n > max ? 'От 0 до $max' : null;
  }

  Future<void> _save() async {
    if (_saving || !_form.currentState!.validate()) {
      return;
    }
    final total =
        int.parse(_hours.text.trim()) * 60 + int.parse(_minutes.text.trim());
    if (total > 60000000) {
      setState(() => _error = 'Слишком большое игровое время');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final game = widget.game.edited(
        status: _status,
        playtimeMinutes: total,
        personalRating: _rating == 0 ? null : _rating,
        notes: _notes.text.trim().isEmpty ? null : _notes.text.trim(),
      );
      if (widget.isNew) {
        await widget.library.add(game);
      } else {
        await widget.library.update(game);
      }
      if (mounted) {
        Navigator.pop(context, true);
      }
    } catch (_) {
      if (mounted) {
        setState(() {
          _saving = false;
          _error = 'Не удалось сохранить запись. Повторите попытку.';
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) => PopScope(
    canPop: !_saving,
    child: Scaffold(
      appBar: AppBar(
        title: Text(widget.isNew ? 'Добавление игры' : 'Редактирование'),
      ),
      body: SafeArea(
        child: Form(
          key: _form,
          child: ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text(
                widget.game.title,
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              const SizedBox(height: 20),
              const Text('Статус прохождения'),
              DropdownButton<GameStatus>(
                key: const Key('edit-status'),
                isExpanded: true,
                value: _status,
                items: GameStatus.values
                    .map(
                      (s) => DropdownMenuItem(value: s, child: Text(s.label)),
                    )
                    .toList(),
                onChanged: _saving
                    ? null
                    : (s) {
                        if (s != null) {
                          setState(() => _status = s);
                        }
                      },
              ),
              const SizedBox(height: 20),
              const Text('Игровое время'),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: TextFormField(
                      key: const Key('edit-hours'),
                      controller: _hours,
                      enabled: !_saving,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Часы'),
                      validator: (v) => _number(v, 1000000),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextFormField(
                      key: const Key('edit-minutes'),
                      controller: _minutes,
                      enabled: !_saving,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(labelText: 'Минуты'),
                      validator: (v) => _number(v, 59),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              const Text('Личная оценка'),
              DropdownButton<int>(
                key: const Key('edit-rating'),
                value: _rating,
                isExpanded: true,
                items: List.generate(
                  11,
                  (i) => DropdownMenuItem(
                    value: i,
                    child: Text(i == 0 ? 'Без оценки' : '$i / 10'),
                  ),
                ),
                onChanged: _saving
                    ? null
                    : (v) {
                        if (v != null) {
                          setState(() => _rating = v);
                        }
                      },
              ),
              const SizedBox(height: 16),
              TextFormField(
                key: const Key('edit-notes'),
                controller: _notes,
                enabled: !_saving,
                maxLength: 2000,
                maxLines: 4,
                decoration: const InputDecoration(labelText: 'Заметки'),
              ),
              if (_error != null)
                Text(
                  _error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              const SizedBox(height: 12),
              FilledButton(
                key: const Key('save-library-game'),
                onPressed: _saving ? null : _save,
                child: Text(_saving ? 'Сохранение…' : 'Сохранить'),
              ),
            ],
          ),
        ),
      ),
    ),
  );
}
