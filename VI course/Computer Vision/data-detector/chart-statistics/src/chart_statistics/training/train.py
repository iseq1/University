"""Обучение пользовательского YOLO-детектора."""
from pathlib import Path

def train_model(dataset_yaml: str|Path, output_dir: str|Path="runs/train", model_size: str="yolov8n.pt", epochs: int=10, batch: int=4, imgsz: int=640, device: str="cpu") -> str:
    """Обучить Ultralytics YOLO и вернуть путь к best.pt."""
    try: from ultralytics import YOLO
    except ImportError as exc: raise RuntimeError("Ultralytics не установлена. Установите poetry install -E yolo") from exc
    if not Path(dataset_yaml).is_file():raise FileNotFoundError(f"Не найден dataset YAML: {dataset_yaml}")
    model=YOLO(model_size)
    result=model.train(data=str(dataset_yaml),epochs=epochs,batch=batch,imgsz=imgsz,device=device,project=str(output_dir),name="chart_detector",exist_ok=True,plots=True)
    best=Path(result.save_dir)/"weights"/"best.pt"
    if not best.exists():raise RuntimeError("Обучение завершилось, но best.pt не найден")
    return str(best)
