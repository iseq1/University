import numpy as np
from pathlib import Path
from chart_statistics.chart_extractor import process_image
from chart_statistics.detector import YoloDetector
from chart_statistics.ocr_engine import OcrEngine

def test_process_image_without_optional_models(tmp_path):
    image=np.zeros((100,100,3),dtype=np.uint8);image[20:90,20:40]=(0,0,255)
    result=process_image(image,1,"test","embedded_image",Path(tmp_path),YoloDetector(tmp_path/"missing.pt"),OcrEngine([]))
    assert result["detector"]=="color_geometry_heuristic"
    assert "warnings" in result
