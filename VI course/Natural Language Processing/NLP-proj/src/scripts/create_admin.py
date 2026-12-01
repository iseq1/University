
"""Создание учетной записи администратора"""

import asyncio

from src.scripts.base import BaseScript
from src.backend.db import Session
from src.backend.service.admin import AdminService


class AdminCreator(BaseScript):
    """Скрипт создания учетной записи администратора"""

    def __init__(self):
        super().__init__()


    @staticmethod
    async def _create_admin() -> None:
        """Инициализация администратора в БД"""

        db = Session()

        try:
            await db.init_db()

            async with db.get_session_factory()() as session:
                service = AdminService(session)
                admin = await service.create_admin()

                print("Учетная запись администратора готова")
                print(f"ID: {admin.source_id}")
                print(f"Email: {admin.email}")
                print(f"Username: {admin.username}")
                print(f"Role: {admin.role}")

        finally:
            await db.close_db()


    def main(self) -> None:
        """Основной метод скрипта"""

        self.parser.parse_args()
        asyncio.run(self._create_admin())


if __name__ == "__main__":
    AdminCreator().main()
