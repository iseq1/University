"""Геометрия сегментов, обнаруживаемых по цветовым переходам."""
import cv2
import numpy as np

def analyze_column_segments(image: np.ndarray, bbox: list[int]) -> list[dict]:
    """Найти цветовые интервалы внутри столбца по переходам между заливками."""
    x1,y1,x2,y2=[int(v) for v in bbox]; h,w=image.shape[:2]
    x1=max(0,x1);x2=min(w,x2);y1=max(0,y1);y2=min(h,y2)
    if x2<=x1 or y2<=y1:return []
    roi=image[y1:y2,x1:x2]
    if roi.size==0:return []
    # Row-wise median is less sensitive to text printed over a segment than a raw mean.
    row_colors=np.median(roi,axis=1).astype(np.float32)
    smooth=cv2.GaussianBlur(row_colors.reshape(-1,1,3),(1,5),0).reshape(-1,3)
    differences=np.linalg.norm(np.diff(smooth,axis=0),axis=1)
    raw_boundaries=[0]+[int(i+1) for i,v in enumerate(differences) if v>45]+[len(smooth)]
    # Merge tiny intervals caused by text anti-aliasing or grid lines.
    boundaries=[raw_boundaries[0]]
    for boundary in raw_boundaries[1:-1]:
        if boundary-boundaries[-1]>=3:boundaries.append(boundary)
    boundaries.append(raw_boundaries[-1])
    intervals=[]
    for a,b in zip(boundaries,boundaries[1:]):
        if b-a<3:continue
        patch=roi[a:b]
        hsv=cv2.cvtColor(patch,cv2.COLOR_BGR2HSV)
        if float(np.median(hsv[:,:,1]))<35:continue
        intervals.append((a,b))
    if not intervals:return []
    total=sum(b-a for a,b in intervals)
    segments=[]
    # In image coordinates, lower segments have larger y values.
    for i,(a,b) in enumerate(reversed(intervals),1):
        patch=roi[a:b,:,:]; mean=np.median(patch.reshape(-1,3),axis=0); rgb=[int(v) for v in mean[::-1]]
        segments.append({"segment_id":i,"bbox":[x1,y1+a,x2,y1+b],"height_px":b-a,"color_rgb":rgb,"color_hex":"#%02X%02X%02X"%tuple(rgb),"geometry_percentage":round((b-a)/total*100,2) if total else None,"selected_percentage":None,"source":"geometry","warnings":["Геометрическая доля рассчитана по высоте найденного цветового интервала; она не является распознанной подписью."]})
    return segments
