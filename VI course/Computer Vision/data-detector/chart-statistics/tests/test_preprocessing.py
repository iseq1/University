import numpy as np
import pytest
from chart_statistics.preprocessing import apply_preprocessing
@pytest.mark.parametrize("method",["original","resize","contrast","clahe","grayscale","adaptive_threshold","clahe_threshold"])
def test_preprocessing_methods(method):
    image=np.full((100,160,3),180,dtype=np.uint8); image[20:80,30:70]=(0,0,255)
    output=apply_preprocessing(image,method)
    assert output.size>0 and output.shape[0]>0

def test_empty_image_rejected():
    with pytest.raises(ValueError): apply_preprocessing(np.array([]),"original")
