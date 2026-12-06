import numpy as np, cv2
from chart_statistics.experiments.runner import run_preprocessing_experiments

def test_experiments_csv(tmp_path):
    p=tmp_path/"x.png";cv2.imwrite(str(p),np.zeros((20,20,3),dtype=np.uint8))
    rows=run_preprocessing_experiments([p],tmp_path/"out")
    assert len(rows)==7 and (tmp_path/"out/experiments/preprocessing.csv").exists()
