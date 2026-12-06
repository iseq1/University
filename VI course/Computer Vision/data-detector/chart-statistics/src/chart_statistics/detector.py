"""YOLO-детектор; отсутствие весов не маскируется эвристикой."""
from pathlib import Path
import logging
import cv2
import numpy as np
logger = logging.getLogger(__name__)
CLASSES = ["bar", "segment", "percentage_label", "column_label", "bottom_value", "legend_item"]

class YoloDetector:
    """Обёртка над Ultralytics YOLO для обученной модели проекта."""
    def __init__(self, weights: str | Path, confidence: float = .25, iou: float = .45, device: str = "cpu"):
        self.weights, self.confidence, self.iou, self.device = Path(weights), confidence, iou, device
        self.model = None; self.error = None
        if self.weights.exists():
            try:
                from ultralytics import YOLO
                self.model = YOLO(str(self.weights))
            except Exception as exc: self.error = str(exc); logger.warning("YOLO недоступна: %s", exc)
        else: self.error = f"Веса не найдены: {self.weights}"
    @property
    def available(self) -> bool: return self.model is not None
    def predict(self, image: np.ndarray) -> list[dict]:
        """Вернуть bounding boxes реальных предсказаний модели; пусто без весов."""
        if not self.available: return []
        result = self.model.predict(image, conf=self.confidence, iou=self.iou, imgsz=640, device=self.device, verbose=False)[0]
        items=[]
        if result.boxes is None: return items
        for box in result.boxes:
            cls=int(box.cls.item()); xyxy=[int(v) for v in box.xyxy[0].tolist()]
            items.append({"class_id": cls, "class_name": CLASSES[cls] if cls < len(CLASSES) else str(cls), "bbox": xyxy, "confidence": float(box.conf.item())})
        return items

def color_geometry_columns(image: np.ndarray) -> list[dict]:
    """Исследовательская эвристика поиска цветных вертикальных областей; это НЕ YOLO."""
    if image is None or image.size == 0: return []
    hsv=cv2.cvtColor(image, cv2.COLOR_BGR2HSV); h,w=image.shape[:2]
    mask=((hsv[:,:,1] > 55) & (hsv[:,:,2] > 70)).astype(np.uint8)
    # Main plotting area is usually central. Excluding the left legend avoids merging
    # a vertical stack of legend swatches into a fake bar.
    x_min=int(w*.12); x_max=int(w*.96); y_min=int(h*.12); y_max=int(h*.88)
    region=mask[y_min:y_max, x_min:x_max]
    col=region.mean(axis=0)
    active=col > .32
    runs=[]; start=None
    for offset,val in enumerate(active):
        if val and start is None: start=offset
        if start is not None and (not val or offset==len(active)-1):
            end=offset if not val else offset+1
            if end-start >= max(10,int(w*.012)): runs.append((start+x_min,end+x_min))
            start=None
    columns=[]
    for a,b in runs:
        local=mask[y_min:y_max,a:b]
        row_fraction=local.mean(axis=1)
        rows=np.where(row_fraction>.28)[0]
        if len(rows)<h*.15: continue
        ya=int(rows.min()+y_min); yb=int(rows.max()+y_min+1)
        if yb-ya<h*.20: continue
        # Discard text/isolated patches: a real bar should be substantially filled.
        fill=float(mask[ya:yb,a:b].mean())
        if fill < .25: continue
        columns.append({"bbox":[int(a),int(ya),int(b),int(yb)],"width":int(b-a),"height":int(yb-ya),"method":"color_geometry_heuristic","fill_ratio":round(fill,3)})
    return columns
