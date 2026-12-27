enum CatalogView { list, grid }

enum CatalogSort { title, year, rating }

class AppSettings {
  final String username;
  final bool isDarkTheme;
  final CatalogView catalogView;
  final CatalogSort defaultSort;
  final bool showCompleted;

  const AppSettings({
    this.username = 'Игрок',
    this.isDarkTheme = true,
    this.catalogView = CatalogView.list,
    this.defaultSort = CatalogSort.title,
    this.showCompleted = true,
  });

  factory AppSettings.fromJson(Map<String, dynamic> json) {
    final name = json['username'];
    final dark = json['is_dark_theme'];
    final view = json['catalog_view'];
    final sort = json['default_sort'];
    final completed = json['show_completed'];
    if (name is! String ||
        name.trim().isEmpty ||
        name.trim().length > 40 ||
        dark is! bool ||
        view is! String ||
        sort is! String ||
        completed is! bool) {
      throw const FormatException('Некорректные настройки');
    }
    final views = CatalogView.values.where((v) => v.name == view);
    final sorts = CatalogSort.values.where((v) => v.name == sort);
    if (views.isEmpty || sorts.isEmpty) {
      throw const FormatException('Неизвестное значение настройки');
    }
    return AppSettings(
      username: name.trim(),
      isDarkTheme: dark,
      catalogView: views.first,
      defaultSort: sorts.first,
      showCompleted: completed,
    );
  }
  Map<String, dynamic> toJson() => {
    'username': username,
    'is_dark_theme': isDarkTheme,
    'catalog_view': catalogView.name,
    'default_sort': defaultSort.name,
    'show_completed': showCompleted,
  };
  AppSettings copyWith({
    String? username,
    bool? isDarkTheme,
    CatalogView? catalogView,
    CatalogSort? defaultSort,
    bool? showCompleted,
  }) => AppSettings(
    username: username ?? this.username,
    isDarkTheme: isDarkTheme ?? this.isDarkTheme,
    catalogView: catalogView ?? this.catalogView,
    defaultSort: defaultSort ?? this.defaultSort,
    showCompleted: showCompleted ?? this.showCompleted,
  );
}
