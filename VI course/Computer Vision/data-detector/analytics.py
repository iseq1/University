# -*- coding: utf-8 -*-
"""Чистые функции подготовки данных для приложения (без Streamlit/Plotly - легко тестировать)."""
import io
import os
import tempfile

import pandas as pd

import chart_digitizer as cd

META = {"Презентация", "Слайд", "Заголовок", "Тип столбца", "№ столбца", "Период", "Метод",
        "Значение под столбцом", "Рост к ПГ, %", "Сумма долей, %", "Цифры под столбцом надёжны"}

# палитра для каналов (для PNG - родные цвета легенды, для остальных - циклическая)
FALLBACK = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2", "#EECA3B", "#B279A2",
            "#FF9DA6", "#9D755D", "#BAB0AC", "#2E5F8A", "#D17A00"]


def channel_columns(df):
    """Каналы (столбцы с долями), реально присутствующие в данных; порядок как в легенде."""
    cols = [c for c in df.columns if c not in META and df[c].notna().any()]
    order = [n for n, _ in cd.PALETTE]
    if all(c in order for c in cols):
        cols = sorted(cols, key=order.index)
    return cols


def color_map(channels):
    native = {n: "#%02x%02x%02x" % c for n, c in cd.NAMED_COLORS.items()}
    out = {}
    for i, ch in enumerate(channels):
        out[ch] = native.get(ch, FALLBACK[i % len(FALLBACK)])
    return out


def slide_label(row):
    head = str(row.get("Заголовок", "") or "")
    return f"Слайд {int(row['Слайд'])} · {head[:80]}" if head else f"Слайд {int(row['Слайд'])}"


def slide_options(df, tag):
    """[(подпись, номер слайда)] для выбранной презентации."""
    g = df[df["Презентация"] == tag].drop_duplicates("Слайд").sort_values("Слайд")
    return [(slide_label(r), int(r["Слайд"])) for _, r in g.iterrows()]


def month_rows(df, tag, slide):
    g = df[(df["Презентация"] == tag) & (df["Слайд"] == slide)]
    return (g[g["Тип столбца"] == "Месяц"].sort_values("№ столбца"),
            g[g["Тип столбца"] == "Период"].sort_values("№ столбца"))


def to_long(rows, chans):
    out = rows.melt(id_vars=["Период"], value_vars=chans, var_name="Канал", value_name="Доля, %")
    return out.dropna(subset=["Доля, %"])


def compare_slides(df, tag, channel, period):
    """Доля канала в выбранном периоде по всем слайдам презентации."""
    g = df[(df["Презентация"] == tag) & (df["Период"] == period)].copy()
    if channel not in g.columns:
        return g.iloc[0:0]
    g = g.dropna(subset=[channel])
    g["Слайд (подпись)"] = g.apply(slide_label, axis=1)
    return g[["Слайд", "Слайд (подпись)", channel, "Значение под столбцом"]].rename(columns={channel: "Доля, %"})


def quality_table(results):
    """Сводка проверок точности по всем загруженным презентациям."""
    rows = []
    for tag, r in results.items():
        for name, key, col in (("Измерение vs напечатанные подписи, п.п.", "checks", "Откл., п.п."),
                               ("Период vs средневзвешенное месяцев, п.п.", "cross", "Откл., п.п."),
                               ("Σ значений под месяцами vs под периодом", "sums", "Разница")):
            d = r[key]
            if d is None or len(d) == 0:
                continue
            a = d[col].abs()
            rows.append({"Презентация": tag, "Проверка": name, "Сравнений": len(a),
                         "Среднее |откл.|": round(a.mean(), 3), "Максимум |откл.|": round(a.max(), 3)})
        w = r["wide"]
        rows.append({"Презентация": tag, "Проверка": "Сумма долей в столбце, % (мин)",
                     "Сравнений": len(w), "Среднее |откл.|": None,
                     "Максимум |откл.|": float(w["Сумма долей, %"].min())})
    return pd.DataFrame(rows)


def _records(df):
    return [{k: (None if pd.isna(v) else v) for k, v in r.items()} for r in df.to_dict("records")]


def excel_bytes(results):
    """Excel-файл (те же листы, что делает chart_digitizer.main) -> bytes."""
    cat = lambda k: [x for r in results.values() for x in _records(r[k])]
    fd, path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    try:
        cd.build_excel(cat("wide"), cat("long"), cat("checks"), cat("cross"), cat("sums"), path)
        with open(path, "rb") as f:
            return f.read()
    finally:
        os.remove(path)


def csv_bytes(df, sep=";", decimal=","):
    return df.to_csv(index=False, sep=sep, decimal=decimal).encode("utf-8-sig")