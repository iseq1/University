"""Визуализация фактических геометрических результатов."""
from pathlib import Path
import cv2

def save_visualization(image, columns: list[dict], path: str | Path) -> None:
    """Нанести рамки найденных цветных столбцов и сохранить изображение."""
    out=image.copy()
    for i,col in enumerate(columns,1):
        x1,y1,x2,y2=col["bbox"]
        cv2.rectangle(out,(x1,y1),(x2,y2),(0,0,255),2)
        cv2.putText(out,f"column {i} [heuristic]",(x1,max(15,y1-5)),cv2.FONT_HERSHEY_SIMPLEX,.45,(0,0,255),1,cv2.LINE_AA)
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);cv2.imwrite(str(p),out)
