import 'package:material_ui/material_ui.dart';

import '../../controllers/settings_controller.dart';
import '../../models/app_settings.dart';

class SettingsScreen extends StatelessWidget {
  final SettingsController controller;
  const SettingsScreen({super.key, required this.controller});

  Future<void> _editName(BuildContext context) async {
    var name = controller.settings.username;
    final form = GlobalKey<FormState>();
    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Имя пользователя'),
        content: Form(
          key: form,
          child: TextFormField(
            initialValue: name,
            autofocus: true,
            maxLength: 40,
            onChanged: (v) => name = v,
            validator: (v) =>
                v == null || v.trim().isEmpty || v.trim().length > 40
                ? 'Введите имя (1–40 символов)'
                : null,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () {
              if (form.currentState!.validate()) {
                Navigator.pop(context, name.trim());
              }
            },
            child: const Text('Сохранить'),
          ),
        ],
      ),
    );
    if (result != null && context.mounted) {
      await controller.save(controller.settings.copyWith(username: result));
    }
  }

  Future<void> _reset(BuildContext context) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Сбросить настройки?'),
        content: const Text('Библиотека игр останется без изменений.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Сбросить'),
          ),
        ],
      ),
    );
    if (confirmed == true && context.mounted) {
      await controller.save(const AppSettings());
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = controller.settings;
    final enabled = controller.ready && !controller.busy;
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        if (controller.busy) const LinearProgressIndicator(),
        if (controller.error != null) ...[
          Text(
            controller.error!,
            style: TextStyle(color: Theme.of(context).colorScheme.error),
          ),
          if (!controller.ready)
            TextButton(
              onPressed: controller.busy ? null : controller.load,
              child: const Text('Повторить'),
            ),
        ],
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: ListTile(
            leading: const Icon(Icons.person_outline),
            title: const Text('Имя пользователя'),
            subtitle: Text(s.username),
            trailing: const Icon(Icons.edit_outlined),
            onTap: enabled ? () => _editName(context) : null,
          ),
        ),
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: SwitchListTile(
            key: const Key('theme-switch'),
            title: const Text('Тёмная тема'),
            value: s.isDarkTheme,
            onChanged: enabled
                ? (v) => controller.save(s.copyWith(isDarkTheme: v))
                : null,
          ),
        ),
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Вид каталога'),
                DropdownButton<CatalogView>(
                  key: const Key('settings-view'),
                  isExpanded: true,
                  value: s.catalogView,
                  items: const [
                    DropdownMenuItem(
                      value: CatalogView.list,
                      child: Text('Список'),
                    ),
                    DropdownMenuItem(
                      value: CatalogView.grid,
                      child: Text('Сетка'),
                    ),
                  ],
                  onChanged: enabled
                      ? (v) {
                          if (v != null) {
                            controller.save(s.copyWith(catalogView: v));
                          }
                        }
                      : null,
                ),
                const Divider(),
                const Text('Сортировка каталога по умолчанию'),
                DropdownButton<CatalogSort>(
                  key: const Key('settings-sort'),
                  isExpanded: true,
                  value: s.defaultSort,
                  items: const [
                    DropdownMenuItem(
                      value: CatalogSort.title,
                      child: Text('По названию'),
                    ),
                    DropdownMenuItem(
                      value: CatalogSort.year,
                      child: Text('Сначала новые'),
                    ),
                    DropdownMenuItem(
                      value: CatalogSort.rating,
                      child: Text('По оценке'),
                    ),
                  ],
                  onChanged: enabled
                      ? (v) {
                          if (v != null) {
                            controller.save(s.copyWith(defaultSort: v));
                          }
                        }
                      : null,
                ),
              ],
            ),
          ),
        ),
        Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: SwitchListTile(
            key: const Key('show-completed'),
            title: const Text('Показывать пройденные'),
            subtitle: const Text(
              'В персональной библиотеке; статистика не изменяется',
            ),
            value: s.showCompleted,
            onChanged: enabled
                ? (v) => controller.save(s.copyWith(showCompleted: v))
                : null,
          ),
        ),
        const SizedBox(height: 16),
        OutlinedButton(
          onPressed: enabled ? () => _reset(context) : null,
          child: const Text('Сбросить настройки'),
        ),
      ],
    );
  }
}
