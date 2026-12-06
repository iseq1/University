"""Сериализация результатов."""
import json
from pathlib import Path
from typing import Any

def save_json(data: Any, path: str | Path) -> None:
    """Сохранить данные JSON с поддержкой кириллицы."""
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    payload=data.model_dump(mode="json") if hasattr(data,"model_dump") else data
    p.write_text(json.dumps(payload,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
