import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../data/facades/network_facade.dart';
import '../../models/game.dart';
import '../../models/app_settings.dart';
import '../../controllers/library_controller.dart';
import '../../widgets/game_card.dart';
import '../../widgets/empty_state.dart';
import '../game_details/game_details_screen.dart';

class CatalogScreen extends StatefulWidget {
  final AppSettings settings;
  final NetworkFacade network;
  final LibraryController library;
  const CatalogScreen({
    super.key,
    required this.network,
    required this.library,
    required this.settings,
  });
  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  final _search = TextEditingController();
  Timer? _debounce;
  int _requestId = 0;
  List<Game> _games = [];
  List<String> _genres = [];
  String? _genre, _lastViewed, _error;
  bool _loading = true;
  late CatalogSort _sort;

  @override
  void initState() {
    super.initState();
    _sort = widget.settings.defaultSort;
    _load();
  }

  @override
  void didUpdateWidget(covariant CatalogScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.settings.defaultSort != widget.settings.defaultSort) {
      _sort = widget.settings.defaultSort;
    }
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    _debounce?.cancel();
    final id = ++_requestId;
    final query = _search.text;
    final genre = _genre;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final games = await widget.network.getGames(search: query, genre: genre);
      final genres = _genres.isEmpty
          ? await widget.network.getGenres()
          : _genres;
      if (!mounted || id != _requestId) return;
      setState(() {
        _games = games;
        _genres = genres;
        _loading = false;
      });
    } catch (_) {
      if (!mounted || id != _requestId) return;
      setState(() {
        _error = 'Не удалось загрузить каталог. Попробуйте ещё раз.';
        _loading = false;
      });
    }
  }

  void _onSearch(String value) {
    _debounce?.cancel();
    ++_requestId; // Не показываем устаревшие ответы, пока ждём следующий запрос
    setState(() {
      _loading = true;
      _error = null;
    });
    _debounce = Timer(const Duration(milliseconds: 300), _load);
  }

  List<Game> get _sorted => [..._games]
    ..sort((a, b) {
      final primary = switch (_sort) {
        CatalogSort.title => a.title.toLowerCase().compareTo(
          b.title.toLowerCase(),
        ),
        CatalogSort.year => b.releaseYear.compareTo(a.releaseYear),
        CatalogSort.rating => b.rating.compareTo(a.rating),
      };
      return primary == 0 ? a.id.compareTo(b.id) : primary;
    });
    
  Future<void> _open(Game game) async {
    final result = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => GameDetailsScreen(
          game: game,
          network: widget.network,
          library: widget.library,
        ),
      ),
    );
    if (!mounted || result == null) return;
    setState(() => _lastViewed = result);
  }

  @override
  Widget build(BuildContext context) {
    final games = _sorted;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextField(
                key: const Key('catalog-search'),
                controller: _search,
                onChanged: _onSearch,
                decoration: InputDecoration(
                  hintText: 'Поиск игр',
                  prefixIcon: const Icon(Icons.search),
                  suffixIcon: IconButton(
                    tooltip: 'Очистить поиск',
                    icon: const Icon(Icons.close),
                    onPressed: () {
                      _search.clear();
                      _load();
                    },
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: DropdownButton<String>(
                      key: const Key('genre-filter'),
                      isExpanded: true,
                      value: _genre ?? '',
                      items: [
                        const DropdownMenuItem(
                          value: '',
                          child: Text('Все жанры'),
                        ),
                        ..._genres.map(
                          (g) => DropdownMenuItem(
                            value: g,
                            child: Text(g, overflow: TextOverflow.ellipsis),
                          ),
                        ),
                      ],
                      onChanged: (value) {
                        setState(() => _genre = value == '' ? null : value);
                        _load();
                      },
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: DropdownButton<CatalogSort>(
                      key: const Key('catalog-sort'),
                      isExpanded: true,
                      value: _sort,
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
                      onChanged: (value) {
                        if (value != null) setState(() => _sort = value);
                      },
                    ),
                  ),
                ],
              ),
              if (!_loading && _error == null) Text('Найдено: ${games.length}'),
              if (_lastViewed != null) Text('Просмотрено: $_lastViewed'),
            ],
          ),
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : _error != null
              ? EmptyState(
                  icon: Icons.cloud_off,
                  title: 'Ошибка загрузки',
                  message: _error!,
                  actionLabel: 'Повторить',
                  onAction: _load,
                )
              : games.isEmpty
              ? const EmptyState(
                  icon: Icons.search_off,
                  title: 'Ничего не найдено',
                  message: 'Попробуй изменить запрос или жанр.',
                )
              : widget.settings.catalogView == CatalogView.grid
              ? GridView.builder(
                  key: const Key('catalog-grid'),
                  padding: const EdgeInsets.all(16),
                  gridDelegate: const SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 220,
                    mainAxisExtent: 240,
                    crossAxisSpacing: 8,
                    mainAxisSpacing: 8,
                  ),
                  itemCount: games.length,
                  itemBuilder: (context, index) {
                    final game = games[index];
                    return Card(
                      child: InkWell(
                        onTap: () => _open(game),
                        child: Padding(
                          padding: const EdgeInsets.all(8),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Expanded(
                                child: SizedBox(
                                  width: double.infinity,
                                  child: GameCover(game: game),
                                ),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                game.title,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: const TextStyle(
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                              Text(
                                '${game.genre} · ${game.releaseYear}',
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                )
              : ListView.separated(
                  key: const Key('catalog-list'),
                  padding: const EdgeInsets.fromLTRB(16, 0, 16, 20),
                  itemCount: games.length,
                  separatorBuilder: (context, index) =>
                      const SizedBox(height: 8),
                  itemBuilder: (context, index) => GameCard(
                    game: games[index],
                    onTap: () => _open(games[index]),
                  ),
                ),
        ),
      ],
    );
  }
}
