import 'package:material_ui/material_ui.dart';

import '../models/game.dart';

class GameCover extends StatelessWidget {
  final Game game;
  const GameCover({super.key, required this.game});

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(10),
    child: Stack(
      fit: StackFit.expand,
      children: [
        Image.asset(
          game.image,
          fit: BoxFit.cover,
          cacheWidth: (180 * MediaQuery.devicePixelRatioOf(context)).ceil(),
          errorBuilder: (context, error, stackTrace) => Container(
            color: const Color(0xFF39354E),
            child: const Center(
              child: Icon(
                Icons.sports_esports_outlined,
                color: Colors.white70,
                size: 36,
              ),
            ),
          ),
        ),
        Align(
          alignment: Alignment.topRight,
          child: Padding(
            padding: const EdgeInsets.all(4),
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: const Color(0xDD14151D),
                borderRadius: BorderRadius.circular(6),
              ),
              child: Padding(
                padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 3),
                child: Text(
                  '★ ${game.rating.toStringAsFixed(1)}',
                  style: const TextStyle(color: Colors.white, fontSize: 11),
                ),
              ),
            ),
          ),
        ),
      ],
    ),
  );
}

class GameCard extends StatelessWidget {
  final Game game;
  final VoidCallback onTap;
  const GameCard({super.key, required this.game, required this.onTap});
  
  @override
  Widget build(BuildContext context) => Card(
    child: InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Row(
          children: [
            SizedBox(width: 76, height: 96, child: GameCover(game: game)),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    game.title,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 6),
                  Text('${game.genre} · ${game.releaseYear}'),
                  const SizedBox(height: 4),
                  Text(
                    game.developer,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: Theme.of(context).textTheme.bodySmall,
                  ),
                ],
              ),
            ),
            const Icon(Icons.chevron_right),
          ],
        ),
      ),
    ),
  );
}
