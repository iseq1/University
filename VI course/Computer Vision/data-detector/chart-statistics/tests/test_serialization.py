import json
from chart_statistics.serializer import save_json

def test_cyrillic_json(tmp_path):
    path=tmp_path/"result.json";save_json({"текст":"месяц"},path)
    assert json.loads(path.read_text(encoding="utf-8"))["текст"]=="месяц"
