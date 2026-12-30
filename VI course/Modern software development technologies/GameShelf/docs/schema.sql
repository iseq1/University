CREATE TABLE library_games (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          game_id INTEGER NOT NULL UNIQUE CHECK(game_id > 0),
          title TEXT NOT NULL CHECK(length(trim(title)) > 0),
          genre TEXT NOT NULL CHECK(length(trim(genre)) > 0),
          image TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'planned' CHECK(status IN ('planned','playing','completed','paused','dropped')),
          playtime_minutes INTEGER NOT NULL DEFAULT 0 CHECK(typeof(playtime_minutes) = 'integer' AND playtime_minutes BETWEEN 0 AND 60000000),
          personal_rating INTEGER CHECK(personal_rating IS NULL OR (typeof(personal_rating) = 'integer' AND personal_rating BETWEEN 1 AND 10)),
          notes TEXT CHECK(notes IS NULL OR length(notes) <= 2000),
          added_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
CREATE INDEX idx_library_status ON library_games(status);
