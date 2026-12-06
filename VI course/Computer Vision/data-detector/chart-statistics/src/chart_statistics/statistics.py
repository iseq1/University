"""Вычисление сводной статистики без подмены отсутствующих значений."""
def summarize_charts(charts: list[dict]) -> dict[str,int]:
    """Посчитать количество обработанных объектов."""
    return {"charts_found":len(charts),"charts_processed":sum(1 for c in charts if c.get("status") != "failed"),"charts_failed":sum(1 for c in charts if c.get("status") == "failed"),"columns_detected":sum(int(c.get("column_count",0)) for c in charts),"segments_detected":sum(int(c.get("segment_count",0)) for c in charts)}

def absolute_errors(predicted, actual):
    """Вернуть MAE и RMSE или None, если нет сопоставимых значений."""
    pairs=[(float(p),float(a)) for p,a in zip(predicted,actual) if p is not None and a is not None]
    if not pairs:return {"mae":None,"rmse":None,"n":0}
    errors=[p-a for p,a in pairs]
    return {"mae":sum(abs(e) for e in errors)/len(errors),"rmse":(sum(e*e for e in errors)/len(errors))**.5,"n":len(errors)}
