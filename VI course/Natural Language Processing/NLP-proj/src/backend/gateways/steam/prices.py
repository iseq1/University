"""Цены игр из публичного магазина Steam, ключ Steam Web API не передаётся"""

import asyncio
from typing import Any

import httpx

from src.backend.core import get_settings, SteamAPIError


BATCH_SIZE = 50
PAUSE_SECONDS = 1.6


async def fetch_store_prices(app_ids: list[int], country: str) -> dict[int, dict[str, Any]]:
    """Текущие цены игр: appid -> {"final", "initial", "currency"}.

    Несколько игр за один запрос магазин отдаёт только с filters=price_overview,
    поэтому запросы идут пачками. Между пачками нужна пауза: у магазина есть лимит
    на частоту запросов. Бесплатные игры, снятые с продажи и недоступные в регионе
    в результат не попадают.
    """

    settings = get_settings()
    prices: dict[int, dict[str, Any]] = {}

    try:
        async with httpx.AsyncClient(timeout=settings.steam_api_timeout) as client:

            for start in range(0, len(app_ids), BATCH_SIZE):
                if start:
                    await asyncio.sleep(PAUSE_SECONDS)

                response = await client.get(
                    url=settings.steam_store_base_url,
                    params={
                        "appids": ",".join(str(app_id) for app_id in app_ids[start:start + BATCH_SIZE]),
                        "cc": country,
                        "filters": "price_overview",
                    }
                )

                if response.status_code == 429:
                    raise SteamAPIError(
                        "Магазин Steam временно ограничил запросы, попробуйте через 5-10 минут"
                    )

                response.raise_for_status()
                payload = response.json()

                if not isinstance(payload, dict):
                    raise SteamAPIError(
                        "Магазин Steam вернул некорректный ответ"
                    )

                for app_id, entry in payload.items():
                    data = entry.get("data") if isinstance(entry, dict) else None

                    # у игр без цены вместо словаря приходит пустой список
                    price = data.get("price_overview") if isinstance(data, dict) else None

                    if price:
                        prices[int(app_id)] = {
                            "final": price["final"] / 100,
                            "initial": price["initial"] / 100,
                            "currency": price["currency"],
                        }

    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise SteamAPIError(
            "Не удалось получить цены из магазина Steam"
        ) from exc

    return prices
