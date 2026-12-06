import numpy as np, cv2
from chart_statistics.geometry_analyzer import analyze_column_segments

def test_segment_percentages_are_normalized():
    image=np.zeros((100,40,3),dtype=np.uint8);image[50:90,:]=(0,0,255);image[10:50,:]=(0,255,0)
    result=analyze_column_segments(image,[0,0,40,100])
    assert len(result)>=1
    assert all(0<=s["geometry_percentage"]<=100 for s in result)
