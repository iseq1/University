"""Проверки HTML-паспорта без обращения к Steam и LLM."""
from src.frontend.components.passport import passport, tiles


def test_passport_escapes_summary():
    data = {
        "steamid": "76561198000000000",
        "profile": {
            "personaname": "Player",
            "profileurl": "https://steamcommunity.com/profiles/76561198000000000",
            "avatarfull": None,
            "country": None,
            "account_created": None,
            "last_logoff": None,
            "state": 0,
            "playing": None
        },
        "badges": {
            "status": "ok",
            "level": 2,
            "xp": 150,
            "xp_level_start": 100,
            "xp_to_next": 50
        }
    }
    html = passport(data, "<script>alert(1)</script>")
    assert "&lt;script&gt;" in html
    assert "<script>" not in html
    assert html.index("gp-fill") < html.index("gp-summary")
    assert "width:50%" in html


def test_tiles_without_friends_or_groups():
    assert "Игр в библиотеке" in tiles({"library": {}, "recent": {}})
