
"""Сохранение файлов и уникальные каталоги запусков."""

from pathlib import Path
from datetime import datetime
from uuid import uuid4
import json
import time

import pandas as pd


def replace_with_retry(
    temp: Path,
    path: Path,
    attempts: int = 20,
    delay: float = 0.25,
) -> None:
    """Заменяет файл с учётом временных блокировок Windows"""

    for attempt in range(attempts):
        try:
            temp.replace(path)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise

            time.sleep(delay)


def write_json(path: Path, data: dict | list) -> None:
    """Сохраняет данные в JSON-файл."""

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')

    temp.write_text(
        json.dumps(
            data,
            ensure_ascii=False,
            indent=2,
            allow_nan=False,
        ),
        encoding='utf-8',
    )

    replace_with_retry(temp, path)


def write_csv(
    path: Path,
    rows: list[dict] | pd.DataFrame,
) -> None:
    """Сохраняет данные в CSV-файл."""

    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')

    pd.DataFrame(rows).to_csv(
        temp,
        index=False,
        encoding='utf-8-sig',
    )

    replace_with_retry(temp, path)


def new_session(root: Path) -> Path:
    """Создаёт уникальную директорию запуска."""

    path = root / (
        datetime.now().strftime('%Y%m%d_%H%M%S')
        + '_'
        + uuid4().hex[:8]
    )

    path.mkdir(parents=True, exist_ok=False)

    return path
