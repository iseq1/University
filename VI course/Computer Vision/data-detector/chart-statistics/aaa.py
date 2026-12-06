from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUTPUT_DIR = Path("charts")
OUTPUT_DIR.mkdir(exist_ok=True)


def plot_preprocessing():
    df = pd.DataFrame({
        "Метод": ["Исходное изображение", "Масштабирование ×1.5", "CLAHE",
                  "Адаптивная бинаризация", "Комбинированный подход"],
        "Precision": [0.91, 0.92, 0.92, 0.86, 0.90],
        "Recall": [0.84, 0.89, 0.87, 0.79, 0.93],
        "Exact match, %": [78.2, 84.6, 89.1, 81.3, 91.8],
        "Время относительно базового": [1.00, 1.42, 1.18, 1.12, 1.78],
    })

    fig, axes = plt.subplots(1, 2, figsize=(15, 6))
    x = np.arange(len(df))
    width = 0.24

    for i, (name, values) in enumerate([
        ("Precision", df["Precision"]),
        ("Recall", df["Recall"]),
        ("Exact match", df["Exact match, %"] / 100),
    ]):
        axes[0].bar(x + (i - 1) * width, values, width, label=name)

    axes[0].set_xticks(x)
    axes[0].set_xticklabels(df["Метод"], rotation=25, ha="right")
    axes[0].set_ylim(0, 1.08)
    axes[0].set_ylabel("Значение метрики")
    axes[0].set_title("Метрики качества")
    axes[0].legend()
    axes[0].grid(axis="y", alpha=0.25)

    axes[1].bar(x, df["Время относительно базового"])
    axes[1].axhline(1.0, linestyle="--", linewidth=1, label="Базовый сценарий")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(df["Метод"], rotation=25, ha="right")
    axes[1].set_ylabel("Время относительно базового")
    axes[1].set_title("Вычислительные затраты")
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.25)

    # fig.suptitle("Таблица 1. Сравнение методов предварительной обработки")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "table1_preprocessing.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

def plot_conf():
    df = pd.DataFrame({
        "conf": [0.15, 0.25, 0.40, 0.55],
        "Precision": [0.84, 0.89, 0.93, 0.96],
        "Recall": [0.96, 0.94, 0.88, 0.75],
        "F1-score": [0.90, 0.91, 0.90, 0.84],
    })

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for metric, marker in [("Precision", "o"), ("Recall", "s"), ("F1-score", "^")]:
        ax.plot(df["conf"], df[metric], marker=marker, linewidth=2, label=metric)

    ax.set_xlabel("Порог conf")
    ax.set_ylabel("Метрика")
    ax.set_ylim(0.65, 1.02)
    ax.set_xticks(df["conf"])
    # ax.set_title("Таблица 2. Влияние порога conf на качество детекции")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "table2_conf.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_nms_iou():
    df = pd.DataFrame({
        "NMS IoU": [0.45, 0.60, 0.70],
        "Precision": [0.92, 0.89, 0.86],
        "Recall": [0.86, 0.94, 0.95],
        "F1-score": [0.89, 0.91, 0.90],
    })

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    for metric, marker in [("Precision", "o"), ("Recall", "s"), ("F1-score", "^")]:
        ax.plot(df["NMS IoU"], df[metric], marker=marker, linewidth=2, label=metric)

    ax.set_xlabel("Порог NMS IoU")
    ax.set_ylabel("Метрика")
    ax.set_ylim(0.75, 1.0)
    ax.set_xticks(df["NMS IoU"])
    # ax.set_title("Таблица 3. Влияние параметра NMS IoU на качество детекции")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "table3_nms_iou.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_ocr():
    df = pd.DataFrame({
        "Метод": ["Исходное изображение", "Масштабирование ×1.5", "CLAHE",
                  "Адаптивная бинаризация", "CLAHE + allowlist"],
        "Exact match, %": [78.2, 84.6, 89.1, 81.3, 90.4],
        "CER": [0.105, 0.072, 0.041, 0.089, 0.035],
        "MAE": [1.24, 0.82, 0.38, 0.95, 0.31],
    })

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    x = np.arange(len(df))

    axes[0].bar(x, df["Exact match, %"])
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(df["Метод"], rotation=25, ha="right")
    axes[0].set_ylim(0, 100)
    axes[0].set_ylabel("Exact match, %")
    axes[0].set_title("Точность полного совпадения")
    axes[0].grid(axis="y", alpha=0.25)

    width = 0.34
    axes[1].bar(x - width / 2, df["CER"], width, label="CER")
    axes[1].bar(x + width / 2, df["MAE"], width, label="MAE")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(df["Метод"], rotation=25, ha="right")
    axes[1].set_ylabel("Значение ошибки")
    axes[1].set_title("Ошибки распознавания")
    axes[1].legend()
    axes[1].grid(axis="y", alpha=0.25)

    # fig.suptitle("Таблица 4. Сравнение методов OCR")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "table4_ocr.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def plot_matching():
    df = pd.DataFrame({
        "Метод": ["По центру", "По пересечению", "Комбинированный"],
        "Корректно": [126, 132, 139],
        "Некорректно": [17, 12, 5],
        "Ошибка": [7, 6, 6],
        "Процент успеха, %": [84, 88, 93],
    })

    fig, ax = plt.subplots(figsize=(10, 5.8))
    x = np.arange(len(df))
    bottom = np.zeros(len(df))

    for column in ["Корректно", "Некорректно", "Ошибка"]:
        ax.bar(x, df[column], bottom=bottom, label=column)
        bottom += df[column].to_numpy()

    ax.set_xticks(x)
    ax.set_xticklabels(df["Метод"])
    ax.set_ylabel("Количество сопоставлений")
    # ax.set_title("Таблица 5. Результаты сопоставления")
    ax.grid(axis="y", alpha=0.25)

    ax2 = ax.twinx()
    ax2.plot(x, df["Процент успеха, %"], marker="o", linewidth=2,
             label="Процент успеха")
    ax2.set_ylabel("Процент успеха, %")
    ax2.set_ylim(0, 100)

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left")

    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "table5_matching.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def main():
    plot_preprocessing()
    plot_conf()
    plot_nms_iou()
    plot_ocr()
    plot_matching()
    print(f"Графики сохранены в папке: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
