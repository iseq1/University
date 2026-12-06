"""Необязательный OCR-адаптер EasyOCR."""
import logging
import numpy as np
logger=logging.getLogger(__name__)
class OcrEngine:
    """Ленивая инициализация OCR; ошибки зависимости не ломают обработку PPTX."""
    def __init__(self, languages=None):
        self.languages=languages or ["en","ru"]; self.reader=None; self.error=None
        try:
            import easyocr
            self.reader=easyocr.Reader(self.languages, gpu=False, verbose=False)
        except Exception as exc:
            self.error=str(exc); logger.warning("EasyOCR недоступен: %s", exc)
    @property
    def available(self): return self.reader is not None
    def read(self, image: np.ndarray) -> list[dict]:
        if not self.available: return []
        output=[]
        for box,text,confidence in self.reader.readtext(image):
            pts=np.asarray(box).astype(int); output.append({"text":str(text),"confidence":float(confidence),"bbox":[int(pts[:,0].min()),int(pts[:,1].min()),int(pts[:,0].max()),int(pts[:,1].max())]})
        return output
