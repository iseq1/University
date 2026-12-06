"""Загрузка конфигурации приложения."""
from pathlib import Path
from typing import Any
import yaml

DEFAULT_CONFIG = {
    "paths": {"presentation": "presentation.pptx", "reports": "reports", "model_weights": "data/models/best.pt", "dataset": "data/dataset"},
    "processing": {"max_image_mb": 40, "render_scale": 1.0, "save_intermediate": True, "use_yolo_if_available": True, "use_ocr_if_available": True, "ocr_languages": ["en", "ru"]},
    "yolo": {"model_size": "yolov8n.pt", "image_size": 640, "confidence": 0.25, "iou": 0.45, "epochs": 10, "batch": 4, "device": "cpu"},
    "dataset": {"seed": 42, "train": 60, "val": 20, "test": 20},
}

def load_config(path: str | Path = "configs/config.yaml") -> dict[str, Any]:
    """Загрузить YAML-конфигурацию и объединить её с безопасными значениями по умолчанию."""
    p = Path(path)
    if not p.exists():
        return DEFAULT_CONFIG.copy()
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    merged = {key: value.copy() for key, value in DEFAULT_CONFIG.items()}
    for section, values in data.items():
        if isinstance(values, dict) and section in merged:
            merged[section].update(values)
        else:
            merged[section] = values
    return merged
