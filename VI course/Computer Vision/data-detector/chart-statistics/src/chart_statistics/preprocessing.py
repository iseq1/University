"""Варианты предварительной обработки изображений."""
import cv2
import numpy as np

def apply_preprocessing(image: np.ndarray, method: str = "original") -> np.ndarray:
    """Применить один из воспроизводимых методов preprocessing."""
    if image is None or image.size == 0:
        raise ValueError("Пустое изображение")
    if method == "original": return image.copy()
    if method == "resize":
        h, w = image.shape[:2]
        scale = min(1.5, max(0.5, 1200 / max(h, w)))
        return cv2.resize(image, (int(w*scale), int(h*scale)), interpolation=cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA)
    if method == "contrast": return cv2.convertScaleAbs(image, alpha=1.25, beta=8)
    if method == "clahe":
        lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab); l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
        return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image.copy()
    if method == "grayscale": return gray
    if method == "adaptive_threshold": return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5)
    if method == "clahe_threshold":
        eq = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        return cv2.adaptiveThreshold(eq, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 5)
    raise ValueError(f"Неизвестный preprocessing: {method}")
