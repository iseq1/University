class Game {
  final int id;
  final String title, description, genre, developer, image;
  final int releaseYear;
  final double rating;
  final List<String> platforms;

  Game({
    required this.id,
    required this.title,
    required this.description,
    required this.genre,
    required this.releaseYear,
    required this.developer,
    required this.rating,
    required List<String> platforms,
    required this.image,
  }) : platforms = List.unmodifiable(platforms) {
    if (id <= 0 ||
        title.trim().isEmpty ||
        genre.trim().isEmpty ||
        !rating.isFinite ||
        rating < 0 ||
        rating > 10 ||
        this.platforms.isEmpty) {
      throw const FormatException('Некорректные данные игры');
    }
  }
  factory Game.fromJson(Map<String, dynamic> json) => Game(
    id: json['id'] as int,
    title: json['title'] as String,
    description: json['description'] as String,
    genre: json['genre'] as String,
    releaseYear: json['release_year'] as int,
    developer: json['developer'] as String,
    rating: (json['rating'] as num).toDouble(),
    platforms: List<String>.from(json['platforms'] as List),
    image: json['image'] as String,
  );
  Map<String, dynamic> toJson() => {
    'id': id,
    'title': title,
    'description': description,
    'genre': genre,
    'release_year': releaseYear,
    'developer': developer,
    'rating': rating,
    'platforms': platforms,
    'image': image,
  };
}
