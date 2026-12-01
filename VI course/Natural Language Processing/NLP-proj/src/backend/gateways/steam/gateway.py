from functools import lru_cache
from typing import Any


from src.backend.gateways.steam.client import SteamAPIClient, SteamAPIError
from src.backend.core import get_settings


class SteamGateway:
    """Шлюз взаимодействия с SteamAPI"""

    def __init__(self):

        self.settings = get_settings()
        self.client = SteamAPIClient(
            api_key=self.settings.steam_api_key.get_secret_value(),
            base_url=self.settings.steam_api_base_url,
            timeout=self.settings.steam_api_timeout,
        )


    async def resolve_vanity_url(self, vanity_url: str) -> str:
        """Получение SteamId по ссылке на Steam-профиль"""

        payload = await self.client.call(
            interface=self.settings.steam_user_interface,
            method=self.settings.steam_resolve_vanity_method,
            vanityurl=vanity_url
        )

        response = payload.get("response", {})
        if response.get("success") != 1 or not response.get("steamid"):
            raise SteamAPIError(
                "URL-адрес профиля Steam не найден"
            )

        return str(response["steamid"])


    async def get_player_summary(self, steam_id: str) -> dict[str, Any]:
        """Получение summary по профилю Steam"""

        payload = await self.client.call(
            interface=self.settings.steam_user_interface,
            method=self.settings.steam_player_summaries_method,
            version="v0002",
            steamids=steam_id
        )

        players = payload.get("response", {}).get("players", [])
        if not players:
            raise SteamAPIError(
                "Профиль Steam не найден или недоступен"
            )

        return players[0]


    async def get_owned_games(self, steam_id: str) -> tuple[list[dict[str, Any]], bool]:
        """Получение библиотеки пользователя"""

        payload = await self.client.call(
            interface=self.settings.steam_player_service_interface,
            method=self.settings.steam_owned_games_method,
            steamid=steam_id,
            include_appinfo=1,
            include_played_free_games=1,
            include_free_sub=1,
            skip_unvetted_apps=0,
            include_family_licenses=1,
            include_all_free_games=1,
        )

        response = payload.get("response", {})
        if "games" not in response and response.get("game_count", response.get("total_count")) != 0:
            return [], False

        return response.get("games") or [], True


    async def get_recently_played_games(self, steam_id: str) -> tuple[list[dict[str, Any]], bool]:
        """Получение последней игровой активности пользователя"""

        payload = await self.client.call(
            interface=self.settings.steam_player_service_interface,
            method=self.settings.steam_recently_played_games_method,
            steamid=steam_id,
        )

        response = payload.get("response", {})
        if "games" not in response and response.get("game_count", response.get("total_count")) != 0:
            return [], False

        return response.get("games") or [], True


    async def get_badges(self, steam_id: str) -> dict[str, Any]:
        """Получение значков"""

        payload = await self.client.call(
            interface=self.settings.steam_player_service_interface,
            method=self.settings.steam_badges_method,
            steamid=steam_id,
        )

        return payload.get("response", {})


    async def get_player_bans(self, steam_id: str) -> dict[str, Any]:
        """Получение steam-банов"""
        
        payload = await self.client.call(
            interface=self.settings.steam_user_interface,
            method=self.settings.steam_player_bans_method,
            steamids=steam_id,
        )
        
        players = payload.get("players", [])
        
        return players[0] if players else {}


    async def get_game_schema(self, app_id: int) -> dict[str, Any]:
        """Получение схемы статистики по игре"""
    
        payload = await self.client.call(
            interface=self.settings.steam_user_stats_interface,
            method=self.settings.steam_schema_for_game_method,
            version="v0002",
            appid=app_id,
            l="russian"
        )
        
        game = payload.get("game", {})

        return game.get("availableGameStats", {})


    async def get_player_achievements(self, steam_id: str, app_id: int) -> dict[str, Any]:
        """Получение достижений в игре пользователя"""
        
        payload = await self.client.call(
            interface=self.settings.steam_user_stats_interface,
            method=self.settings.steam_player_achievements_method,
            steamid=steam_id,
            appid=app_id,
            l="russian"
        )
        
        return payload.get("playerstats", {})


    async def get_global_achievements(self, app_id: int) -> list[dict[str, Any]]:
        """Получение глобальных достижений по игре"""

        payload = await self.client.call(
            interface=self.settings.steam_user_stats_interface, 
            method=self.settings.steam_global_achievements_percentage_for_app_method,
            version="v0002",
            gameid=app_id
        )
        
        return payload.get("achievementpercentages", {}).get("achievements", [])


    async def get_game_stats(self, steam_id: str, app_id: int) -> list[dict[str, Any]]:
        """Получение статистики игры"""

        payload = await self.client.call(
            interface=self.settings.steam_user_stats_interface,
            method=self.settings.steam_user_stats_for_game_method,
            version="v0002",
            steamid=steam_id,
            appid=app_id
        )
        
        return payload.get("playerstats", {}).get("stats", [])


    async def get_store_details(self, app_id: int) -> dict[str, Any]:
        """Публичный Steam Store API, без передачи ключа Steam Web API"""

        import httpx

        try:
            async with httpx.AsyncClient(timeout=self.settings.steam_api_timeout) as client:

                response = await client.get(
                    url=self.settings.steam_store_base_url,
                    params={
                        "appids": app_id,
                        "l": "russian"
                    }
                )
                response.raise_for_status()
                entry = response.json().get(str(app_id), {})
                return entry.get("data", {}) if entry.get("success") else {}

        except (httpx.HTTPError, ValueError, AttributeError) as exc:
            raise SteamAPIError(
                "Не удалось получить данные магазина Steam"
            ) from exc


@lru_cache(maxsize=1)
def get_llm_gateway() -> SteamGateway:
    """Получение SteamAPI-шлюза"""
    return SteamGateway()
