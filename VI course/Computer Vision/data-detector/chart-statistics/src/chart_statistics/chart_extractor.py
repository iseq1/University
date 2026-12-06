"""Извлечение объектов-кандидатов и обработка диаграмм на изображениях слайдов."""
from pathlib import Path
import cv2
import numpy as np
from .detector import YoloDetector, color_geometry_columns
from .geometry_analyzer import analyze_column_segments
from .ocr_engine import OcrEngine
from .preprocessing import apply_preprocessing
from .visualizer import save_visualization

def process_image(image: np.ndarray, slide_number: int, chart_id: str, source_type: str, output_dir: Path, detector: YoloDetector, ocr: OcrEngine) -> dict:
    """Обработать один визуальный объект, честно указывая активные методы."""
    h,w=image.shape[:2]; yolo_boxes=detector.predict(image) if detector.available else []
    columns=[]; method="yolo" if detector.available else "color_geometry_heuristic"
    if detector.available:
        bars=[x for x in yolo_boxes if x["class_name"] in {"bar","segment"}]
        columns=[{"bbox":x["bbox"],"method":"yolo","confidence":x["confidence"]} for x in bars]
    if not columns: columns=color_geometry_columns(image)
    # Keep a visible distinction: fallback output is never called YOLO output.
    texts=ocr.read(image) if ocr.available else []
    for item in columns:
        item["segments"]=analyze_column_segments(image,item["bbox"])
        item["label"]=None;item["bottom_value"]=None
        # Associate OCR only when text center falls within or immediately near the column.
        x1,y1,x2,y2=item["bbox"]
        for text in texts:
            tx1,ty1,tx2,ty2=text["bbox"]; cx=(tx1+tx2)/2
            if x1-12<=cx<=x2+12 and (ty1<y1 or ty2>y2):
                if ty2<y1: item["label"]=text["text"]
                elif ty1>y2: item["bottom_value"]=text["text"]
        for seg in item["segments"]:
            seg["ocr_percentage"]=None;seg["calculated_percentage"]=None;seg["confidence"]=None;seg["raw_ocr_text"]=None
            # Percent OCR values are deliberately not guessed from whole-slide text boxes.
            seg["warnings"].append("Процент OCR не сопоставлен: требуется OCR-кандидат внутри сегмента и проверка формата.")
    chart_dir=output_dir/"visualizations"/"analysis"; chart_dir.mkdir(parents=True,exist_ok=True)
    vis_path=chart_dir/f"slide_{slide_number:03d}_{chart_id}.png"
    save_visualization(image,columns,vis_path)
    return {"chart_id":chart_id,"slide_number":slide_number,"source_type":source_type,"image_path":None,"width":w,"height":h,"column_count":len(columns),"segment_count":sum(len(c.get("segments",[])) for c in columns),"columns":[{"column_id":i,"bbox":c["bbox"],"label":c.get("label"),"bottom_value":c.get("bottom_value"),"segments":c.get("segments",[])} for i,c in enumerate(columns,1)],"detector":"yolo" if detector.available and yolo_boxes else "color_geometry_heuristic","detector_predictions":yolo_boxes,"ocr_engine":"easyocr" if ocr.available else "not_available","ocr_texts":texts,"visualization_path":str(vis_path),"warnings":([] if detector.available else [f"YOLO не использована: {detector.error}. Геометрическая эвристика является отдельным baseline."])+([] if ocr.available else [f"OCR не использован: {ocr.error or 'EasyOCR не установлен'}."])}
