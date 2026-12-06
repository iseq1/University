"""API-роуты импорта и получения данных профилей Steam"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.core import get_settings, SteamIdentifierError, SteamAPIError
from src.backend.db import User, Session
from src.backend.service import SteamProfileService
from src.backend.service.passport import SteamPassportService
from src.backend.api.schemas import SteamProfileResponse, SteamProfileRequest, SteamPricesRequest
from src.backend.api.deps import get_current_user
from src.backend.gateways.steam.prices import fetch_store_prices


class SteamRouter:
    """API-класс, описывающий endpoint-ы импорта и получения данных профилей Steam"""


    def __init__(self):
        self.router = APIRouter(prefix="/api/v1/steam", tags=["steam"])
        self.settings = get_settings()
        self._register_routes()


    def _register_routes(self) -> None:
        """Регистрация endpoint-ов авторизации"""

        self.router.add_api_route(
            "/profile",
            endpoint=self.import_steam_profile,
            methods=["POST"],
            response_model=SteamProfileResponse,
            status_code=status.HTTP_200_OK,
        )

        self.router.add_api_route(
            "/passport",
            endpoint=self.get_passport,
            methods=["POST"]
        )

        self.router.add_api_route(
            "/prices",
            endpoint=self.get_prices,
            methods=["POST"]
        )


    async def import_steam_profile(
        self,
        data: SteamProfileRequest,
        _: User = Depends(get_current_user),
        session: AsyncSession = Depends(Session().get_session),
    ) -> SteamProfileResponse:
        """Импорт данных Steam-профиля"""

        if not self.settings.steam_api_key or not self.settings.steam_api_key.get_secret_value().strip():
            raise HTTPException(
                status_code=503,
                detail="Ключ Steam Web API не настроен"
            )

        try:
            profile, cached = await SteamProfileService(session).get_steam_profile_info(
                identifier=data.profile_url,
                refresh=data.refresh
            )

        except SteamIdentifierError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc)
            ) from exc

        except SteamAPIError as exc:
            raise HTTPException(
                status_code=502,
                detail=str(exc)
            ) from exc

        return SteamProfileResponse(
            steam_id=str(profile["steam_id"]),
            profile=profile,
            cached=cached
        )


    async def get_passport(
        self,
        data: SteamProfileRequest,
        _: User = Depends(get_current_user),
        session: AsyncSession = Depends(Session().get_session)
    ) -> dict:
        """Расширенный импорт данных Steam-профиля"""

        if not self.settings.steam_api_key or not self.settings.steam_api_key.get_secret_value().strip():
            raise HTTPException(
                status_code=503,
                detail="Ключ Steam Web API не настроен"
            )

        try:
            return await SteamPassportService(session).get_passport(data.profile_url, data.refresh)

        except SteamIdentifierError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc)
            ) from exc

        except SteamAPIError as exc:
            raise HTTPException(
                status_code=502,
                detail=str(exc)
            ) from exc


    async def get_prices(
        self,
        data: SteamPricesRequest,
        _: User = Depends(get_current_user),
    ) -> dict:
        """Текущие цены игр в магазине Steam"""

        country = data.country.lower()

        try:
            found = await fetch_store_prices(sorted(set(data.app_ids)), country)

        except SteamAPIError as exc:
            raise HTTPException(
                status_code=502,
                detail=str(exc)
            ) from exc

        return {
            "country": country,
            "currency": next(iter(found.values()))["currency"] if found else None,
            "prices": {
                str(app_id): {"final": price["final"], "initial": price["initial"]}
                for app_id, price in found.items()
            },
        }
