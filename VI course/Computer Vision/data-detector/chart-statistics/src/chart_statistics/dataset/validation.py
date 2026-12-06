"""Проверка синтаксиса и диапазонов YOLO-разметки."""
from pathlib import Path

def validate_labels(root: str | Path, class_count: int=6) -> dict:
    """Проверить все label-файлы и вернуть ошибки, не изменяя данные."""
    root=Path(root); errors=[]; files=0; objects=0
    for path in (root/"labels").rglob("*.txt"):
        files+=1
        for line_no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip():continue
            parts=line.split()
            try:
                if len(parts)!=5: raise ValueError("ожидалось 5 полей")
                cls=int(parts[0]); vals=[float(v) for v in parts[1:]]
                if not 0<=cls<class_count:raise ValueError("class id вне диапазона")
                if any(v<0 or v>1 for v in vals):raise ValueError("координаты/размеры вне [0,1]")
                if vals[2]<=0 or vals[3]<=0:raise ValueError("ширина/высота должны быть положительными")
                objects+=1
            except Exception as exc:errors.append(f"{path}:{line_no}: {exc}")
    return {"files":files,"objects":objects,"errors":errors,"valid":not errors}
