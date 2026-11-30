
from pathlib import Path
from datetime import datetime, timezone
from uuid import UUID, uuid4
from typing import Literal

import unicodedata
import json
import hashlib
import secrets

from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text


class Finance(BaseModel):
    """Модель финансовой операции с валидацией входных данных."""

    transaction_id: UUID = Field(default_factory=uuid4)
    type: Literal['income', 'expense']

    # Сумма в минимальных единицах валюты (копейки, центы)
    amount_minor: int = Field(gt=0, le=10**15, strict=True)

    currency: Literal['RUB', 'USD', 'EUR']
    category: str
    description: str = ''
    merchant: str | None = None

    transaction_date: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # Версия схемы данных для совместимости при ее изменении
    schema_version: Literal[1] = 1


def canonical(data: Finance) -> bytes:
    """
    Каноническая сериализация финансовой операции.

    Приводит данные к единому формату, чтобы одинаковые
    финансовые операции имели одинаковое байтовое представление.
    """

    d = data.model_dump(mode='json')

    # Дата операции должна содержать информацию о часовом поясе
    if data.transaction_date.utcoffset() is None:
        raise ValueError('Timezone required')

    # Приводим дату к UTC и единому формату представления
    d['transaction_date'] = data.transaction_date.astimezone(
        timezone.utc
    ).isoformat(timespec='microseconds')

    # Нормализуем Unicode-строки для единообразного представления
    d = {
        k: unicodedata.normalize('NFC', v)
        if isinstance(v, str) else v
        for k, v in d.items()
    }

    # Фиксируем порядок ключей и исключаем лишние пробелы
    return json.dumps(
        d,
        sort_keys=True,
        ensure_ascii=False,
        separators=(',', ':')
    ).encode()


def commitment(data: Finance, salt: bytes) -> bytes:
    """
    Формирование SHA-256 хеша финансовой операции.

    Хеш вычисляется на основе префикса протокола, случайной
    соли и канонического представления данных.
    """

    if len(salt) != 32:
        raise ValueError('32-byte salt required')

    # Префикс отделяет хеши данного протокола от других схем хеширования
    return hashlib.sha256(
        b'AFL:v1\x00' + salt + canonical(data)
    ).digest()


class Store:
    """
    Локальное хранилище финансовых операций на основе SQLite.

    Хранит полные данные транзакций, соль, хеши,
    идентификаторы записей в блокчейне и статусы регистрации.
    """

    def __init__(self, path=None):
        """Подключение к локальной БД и инициализация таблицы записей."""

        # Если путь не задан, используем БД в корне проекта
        if path is None:
            path = Path(__file__).resolve().parents[2] / 'ledger.db'

        self.engine = create_engine('sqlite:///' + str(path))

        # Создаем таблицу при первом запуске приложения
        with self.engine.begin() as c:
            c.execute(
                text(
                    'CREATE TABLE IF NOT EXISTS records ('
                    'id TEXT PRIMARY KEY, '
                    'scope TEXT NOT NULL, '
                    'payload TEXT NOT NULL, '
                    'salt TEXT NOT NULL, '
                    'digest TEXT NOT NULL, '
                    'chain_key TEXT NOT NULL, '
                    'status TEXT NOT NULL, '
                    'tx TEXT, '
                    'previous TEXT, '
                    'block INTEGER)'
                )
            )


    def add(self, data, scope, key, previous=None):
        """
        Добавление финансовой операции в локальное хранилище.

        Генерирует случайную соль, вычисляет хеш операции
        и сохраняет запись со статусом LOCAL_ONLY.

        Возвращает идентификатор созданной записи.
        """

        # Генерируем криптографически стойкую 32-байтовую соль
        salt = secrets.token_bytes(32)

        # Вычисляем хеш для последующей регистрации в блокчейне
        digest = commitment(data, salt)

        id = str(data.transaction_id)

        # До регистрации в блокчейне запись существует только локально
        with self.engine.begin() as c:
            c.execute(
                text(
                    'INSERT INTO records VALUES ('
                    ':id, :scope, :payload, :salt, :digest, :key, '
                    "'LOCAL_ONLY', NULL, :previous, NULL)"
                ),
                dict(
                    id=id,
                    scope=scope,
                    payload=data.model_dump_json(),
                    salt=salt.hex(),
                    digest=digest.hex(),
                    key=key.hex(),
                    previous=previous
                )
            )

        return id


    def rows(self, scope):
        """
        Получение всех записей для заданного контекста работы.

        Контекст позволяет разделять операции разных пользователей,
        сетей и экземпляров смарт-контракта.
        """

        with self.engine.connect() as c:
            return [
                dict(r) for r in c.execute(
                    text(
                        'SELECT * FROM records WHERE scope = :s'
                    ),
                    {'s': scope}
                ).mappings()
            ]


    def state(self, id, status, tx=None, block=None):
        """
        Обновление состояния финансовой операции.

        Изменяет статус записи, хеш блокчейн-транзакции
        и номер блока при наличии соответствующих значений.
        """

        with self.engine.begin() as c:
            c.execute(
                text(
                    'UPDATE records SET '
                    'status = :s, '
                    'tx = coalesce(:t, tx), '
                    'block = coalesce(:b, block) '
                    'WHERE id = :i'
                ),
                dict(
                    s=status,
                    t=tx,
                    b=block,
                    i=id
                )
            )

        # COALESCE позволяет сохранить предыдущие значения
        # tx и block, если новые значения не были переданы.
