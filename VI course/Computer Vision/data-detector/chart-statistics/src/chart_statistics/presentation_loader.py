"""Чтение слайдов PowerPoint и извлечение изображений/нативных диаграмм."""
from pathlib import Path
import logging
from pptx import Presentation
from .exceptions import PresentationError

logger = logging.getLogger(__name__)

def load_presentation(path: str | Path) -> list[dict]:
    """Извлечь изображения и доступные нативные данные со всех слайдов."""
    path = Path(path)
    if not path.is_file(): raise PresentationError(f"Файл презентации не найден: {path}")
    if path.suffix.lower() != ".pptx": raise PresentationError("Ожидается файл .pptx")
    try: prs = Presentation(str(path))
    except Exception as exc: raise PresentationError(f"Не удалось открыть презентацию: {exc}") from exc
    slides = []
    for index, slide in enumerate(prs.slides, 1):
        images, charts, texts = [], [], []
        for shape_index, shape in enumerate(slide.shapes, 1):
            try:
                if shape.has_chart:
                    chart_data = {"chart_type": str(shape.chart.chart_type), "series": []}
                    for series in shape.chart.series:
                        chart_data["series"].append({"name": series.name, "values": list(series.values), "categories": [str(c.label) for c in shape.chart.plots[0].categories] if shape.chart.plots else []})
                    charts.append({"shape_index": shape_index, "bbox": [shape.left, shape.top, shape.width, shape.height], "data": chart_data})
            except Exception as exc: logger.warning("Слайд %s: не удалось извлечь данные диаграммы: %s", index, exc)
            if shape.shape_type == 13:
                images.append({"shape_index": shape_index, "blob": shape.image.blob, "ext": shape.image.ext, "bbox": [shape.left, shape.top, shape.width, shape.height]})
            if getattr(shape, "has_text_frame", False) and shape.text.strip(): texts.append({"text": shape.text.strip(), "shape_index": shape_index})
        slides.append({"slide_number": index, "images": images, "native_charts": charts, "texts": texts, "shape_count": len(slide.shapes)})
    return slides
