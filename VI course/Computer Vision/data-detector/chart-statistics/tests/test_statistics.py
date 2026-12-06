from chart_statistics.statistics import absolute_errors, summarize_charts

def test_absolute_errors():
    assert absolute_errors([40,43],[40,40])["mae"]==1.5
    assert absolute_errors([],[])["mae"] is None

def test_summary():
    s=summarize_charts([{"column_count":2,"segment_count":5},{"status":"failed"}])
    assert s["charts_found"]==2 and s["charts_failed"]==1
