from chart_statistics.metrics import cer, numeric_accuracy

def test_cer(): assert cer("chart","chart")==0 and cer("cat","cut")>0

def test_numeric_accuracy():
    assert numeric_accuracy([40,51],[40,50],1)==1
    assert numeric_accuracy([],[]) is None
