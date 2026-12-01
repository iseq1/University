"""Расширенные данные паспорта Steam для пользовательского интерфейса."""
import asyncio
from datetime import datetime, timezone
from typing import Any

from src.backend.core import SteamAPIError
from src.backend.service.steam import SteamProfileService


def iso(value):
    return datetime.fromtimestamp(value, tz=timezone.utc).isoformat() if value else None


async def optional(awaitable, default):
    """Недоступность дополнительного раздела не отменяет весь паспорт."""
    try:
        return await awaitable
    except SteamAPIError:
        return default


class SteamPassportService(SteamProfileService):
    """Сбор данных для карточки и вкладок без изменения контракта генерации."""

    async def get_passport(self, identifier: str, refresh: bool = False) -> dict[str, Any]:
        profile, cached = await self.get_steam_profile_info(identifier=identifier, refresh=refresh)
        sid = profile["steam_id"]
        public = profile.get("community_visibility_state") == 3
        bans, badges = await asyncio.gather(
            optional(self.gateway.get_player_bans(sid), {}),
            optional(self.gateway.get_badges(sid), {}) if public else asyncio.sleep(0, result={}),
        )
        games = []
        for game in profile.get("games", []) if public else []:
            appid = game.get("app_id")
            if not appid:
                continue
            hours = game.get("playtime_forever") or 0
            icon = game.get("img_icon_url")
            games.append({"appid": appid, "name": game.get("name") or f"app {appid}",
                          "hours": hours, "minutes": round(hours * 60),
                          "icon": f"https://media.steampowered.com/steamcommunity/public/images/apps/{appid}/{icon}.jpg" if icon else None,
                          "last_played": iso(game.get("last_played"))})
        games.sort(key=lambda g: g["minutes"], reverse=True)
        recent = [{"appid": g["app_id"], "name": g.get("name") or f"app {g['app_id']}",
                   "hours_2w": g.get("playtime_2weeks") or 0} for g in profile.get("recent_games", []) if public and g.get("app_id")]
        lib_ok = public and profile.get("games_available")
        rec_ok = public and profile.get("recent_games_available")
        never = sum(not g["minutes"] for g in games)
        library = {"status": "ok" if lib_ok else "hidden", "games": games,
                   "game_count": len(games) if lib_ok else None, "total_hours": sum(g["hours"] for g in games) if lib_ok else None,
                   "never_played": never if lib_ok else None, "never_played_pct": round(100 * never / len(games), 1) if games else None}
        return {"steamid": sid, "cached": cached, "generation_profile": profile,
                "profile": {"personaname": profile.get("persona_name"), "profileurl": profile.get("profile_url"),
                            "avatarfull": profile.get("avatar_url"), "country": profile.get("country_code"),
                            "account_created": iso(profile.get("created_at_unix")), "last_logoff": iso(profile.get("last_logoff")),
                            "visibility": profile.get("community_visibility_state"), "state": profile.get("persona_state") or 0,
                            "playing": profile.get("playing")},
                "badges": {"status": "ok" if "player_level" in badges else "hidden", "level": badges.get("player_level"),
                           "xp": badges.get("player_xp"), "xp_to_next": badges.get("player_xp_needed_to_level_up"),
                           "xp_level_start": badges.get("player_xp_needed_current_level"), "count": len(badges.get("badges", [])) if badges else None},
                "bans": {"status": "ok" if bans else "error", "community_banned": bans.get("CommunityBanned"),
                         "vac_bans": bans.get("NumberOfVACBans"), "game_bans": bans.get("NumberOfGameBans"),
                         "days_since_last_ban": bans.get("DaysSinceLastBan"), "economy_ban": bans.get("EconomyBan")},
                "library": library, "recent": {"status": "ok" if rec_ok else "hidden", "games": recent,
                                                "count": len(recent) if rec_ok else None, "hours_2w": sum(g["hours_2w"] for g in recent) if rec_ok else None},
                "top_game": await self.get_top_game(sid, games[0]) if lib_ok and games and games[0]["minutes"] else None}

    async def get_top_game(self, sid, game):
        appid = game["appid"]
        store, schema, player, global_ach, stats = await asyncio.gather(
            optional(self.gateway.get_store_details(appid), {}), optional(self.gateway.get_game_schema(appid), {}),
            optional(self.gateway.get_player_achievements(sid, appid), {}), optional(self.gateway.get_global_achievements(appid), []),
            optional(self.gateway.get_game_stats(sid, appid), []))
        meta = {a["name"]: a for a in schema.get("achievements", [])}
        names = {a["name"]: a.get("displayName") for a in schema.get("stats", [])}
        pct = {a["name"]: a.get("percent") for a in global_ach}
        raw = player.get("achievements", [])
        items = []
        for a in raw:
            if a.get("achieved"):
                key = a["apiname"]
                m = meta.get(key, {})
                items.append({"name": a.get("name") or m.get("displayName") or key,
                              "description": a.get("description") or m.get("description"), "icon": m.get("icon"),
                              "global_percent": pct.get(key), "unlocktime": iso(a.get("unlocktime"))})
        items.sort(key=lambda a: a["global_percent"] if a["global_percent"] is not None else 101)
        return {**game, "store": {"header_image": store.get("header_image"), "description": store.get("short_description"),
                "genres": [g["description"] for g in store.get("genres", [])], "categories": [g["description"] for g in store.get("categories", [])],
                "developers": store.get("developers", []), "publishers": store.get("publishers", []), "is_free": store.get("is_free"),
                "release_date": (store.get("release_date") or {}).get("date"), "metacritic": (store.get("metacritic") or {}).get("score")},
                "achievements": {"status": "ok" if raw else "none" if player.get("success") else "error", "total": len(raw),
                                 "unlocked": len(items), "unlocked_pct": round(100 * len(items) / len(raw), 1) if raw else 0, "list": items},
                "stats": [{"name": names.get(s["name"]) or s["name"], "value": s["value"]} for s in stats]}
