from pathlib import Path
from chart_statistics.experiments.runner import run_preprocessing_experiments

if __name__ == "__main__":
    images = list(Path("reports/extracted").rglob("*.png"))[:10]
    rows = run_preprocessing_experiments(images, "reports")
    print(f"Строк эксперимента: {len(rows)}")
