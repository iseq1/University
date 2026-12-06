"""Метрики OCR и геометрического регрессионного качества."""
from .statistics import absolute_errors

def cer(reference: str, hypothesis: str) -> float:
    """Character Error Rate на основе расстояния Левенштейна."""
    if not reference:return 0.0 if not hypothesis else 1.0
    prev=list(range(len(hypothesis)+1))
    for i,a in enumerate(reference,1):
        cur=[i]
        for j,b in enumerate(hypothesis,1):cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(a!=b)))
        prev=cur
    return prev[-1]/len(reference)

def numeric_accuracy(predicted, actual, tolerance: float=0.5) -> float|None:
    pairs=[(p,a) for p,a in zip(predicted,actual) if p is not None and a is not None]
    return None if not pairs else sum(abs(float(p)-float(a))<=tolerance for p,a in pairs)/len(pairs)

__all__=["cer","numeric_accuracy","absolute_errors"]
