from chart_statistics.dataset.generator import generate_dataset
from chart_statistics.dataset.validation import validate_labels

def test_generate_dataset(tmp_path):
    result=generate_dataset(tmp_path,train=2,val=1,test=1,seed=7)
    assert result["total_images"]==4
    check=validate_labels(tmp_path)
    assert check["files"]==4 and check["valid"],check["errors"]
