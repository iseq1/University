"""Короткие воспроизводимые эксперименты preprocessing на реальной презентации."""
from pathlib import Path
import time
import cv2
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from ..preprocessing import apply_preprocessing

METHODS=["original","resize","contrast","clahe","grayscale","adaptive_threshold","clahe_threshold"]
def run_preprocessing_experiments(image_paths: list[Path], output_dir: str|Path) -> list[dict]:
    """Измерить время preprocessing; не выдавать его за метрику качества OCR/детекции."""
    out=Path(output_dir);(out/"experiments").mkdir(parents=True,exist_ok=True);(out/"figures").mkdir(parents=True,exist_ok=True)
    rows=[]
    for path in image_paths:
        image=cv2.imread(str(path))
        if image is None:continue
        for method in METHODS:
            start=time.perf_counter();processed=apply_preprocessing(image,method);elapsed=(time.perf_counter()-start)*1000
            rows.append({"image":path.name,"method":method,"elapsed_ms":round(elapsed,3),"input_shape":str(image.shape),"output_shape":str(processed.shape),"quality_metric":None,"quality_status":"not_measured_without_ground_truth"})
    pd.DataFrame(rows).to_csv(out/"experiments"/"preprocessing.csv",index=False)
    if rows:
        df=pd.DataFrame(rows).groupby("method",as_index=False).elapsed_ms.mean()
        fig,ax=plt.subplots(figsize=(8,4));ax.bar(df.method,df.elapsed_ms);ax.set_ylabel("Среднее время, мс");ax.set_title("Время preprocessing (качество не оценивалось)");ax.tick_params(axis="x",rotation=25);fig.tight_layout();fig.savefig(out/"figures"/"preprocessing_runtime.png");plt.close(fig)
    return rows
