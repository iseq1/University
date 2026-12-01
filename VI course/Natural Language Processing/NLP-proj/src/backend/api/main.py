"""Точка входа в приложение FastAPI """

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.backend.core import get_settings, HEALTHCHECK_PATH
from src.backend.utils import setup_logging
from src.backend.service.admin import AdminService
from src.backend.db import Session
from src.backend.api.routes import (
    AuthRouter,
    SteamRouter,
    AdminRouter,
    EvaluationRouter,
    GenerationRouter,
    HitlRouter,
)

settings = get_settings()
setup_logging(settings)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Инициализация и закрытие БД-ресурсов приложения"""
    session = Session()
    try:
        logger.info("Initializing database")
        await session.init_db()
        logger.info("Database initialized")

        if settings.admin_auto_create:
            logger.info("Initializing admin account")

            async with session.get_session_factory()() as db:
                service = AdminService(db)
                await service.create_admin()

        yield
    finally:
        logger.info("Closing database connection")
        await session.close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Автоматическая генерация саммари профиля Steam",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(AuthRouter().router)
app.include_router(SteamRouter().router)
app.include_router(AdminRouter().router)
app.include_router(EvaluationRouter().router)
app.include_router(GenerationRouter().router)
app.include_router(HitlRouter().router)


@app.get(HEALTHCHECK_PATH, tags=["system"])
async def healthcheck() -> dict[str, str]:
    """Возвращает статус работоспособности приложения"""
    logger.debug("Health check requested")
    return {"status": "ok"}
