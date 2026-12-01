
"""Сервис инициализации учетной записи администратора"""

import logging

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.backend.core import get_settings, UserRole
from src.backend.db import User
from src.backend.utils.security import Security


logger = logging.getLogger(__name__)


class AdminService:
    """Класс, описывающий инициализацию администратора"""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.settings = get_settings()
        self.security = Security()


    async def create_admin(self) -> User:
        """Создание учетной записи администратора"""

        email = self.settings.admin_email
        username = self.settings.admin_username
        secret = self.settings.admin_password

        if not email or not username:
            raise ValueError(
                "Не указаны учетные данные администратора"
            )

        result = await self.session.execute(
            select(User).where(
                or_(
                    User.email == email,
                    User.username == username,
                )
            )
        )

        existing = result.scalars().all()

        if existing:
            if (
                len(existing) == 1
                and existing[0].email == email
                and existing[0].username == username
                and existing[0].role == UserRole.ADMIN.value
                and existing[0].is_active
            ):
                logger.info(
                    "Учетная запись администратора уже существует"
                )
                return existing[0]

            raise ValueError(
                "Email или имя администратора уже заняты "
                "другой либо неактивной учетной записью"
            )

        if secret is None:
            raise ValueError("Не указан пароль администратора")

        password = secret.get_secret_value()

        if len(password) < 12 or len(password.encode("utf-8")) > 72:
            raise ValueError(
                "Пароль должен содержать не менее 12 символов "
                "и не более 72 байт"
            )

        admin = User(
            email=email,
            username=username,
            hashed_password=self.security.hash_password(password),
            role=UserRole.ADMIN.value,
            is_active=True,
        )

        self.session.add(admin)

        try:
            await self.session.commit()
            await self.session.refresh(admin)
        except Exception:
            await self.session.rollback()
            raise

        logger.info(
            "Учетная запись администратора успешно создана"
        )

        return admin
