# -*- coding: utf-8 -*-
"""
Streamlit-приложение: загрузка презентации -> распознавание диаграмм -> аналитика.

Запуск:   streamlit run app.py
Рядом должны лежать chart_digitizer.py, analytics.py и (желательно) digit_templates.npz.
"""
import hashlib
import os
import shutil
import tempfile

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import analytics as an
import chart_digitizer as cd

st.set_page_config(page_title="Анализ диаграмм из презентаций", page_icon="📊", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 1.6rem;}
    .hero {background: linear-gradient(120deg,#1f3c88 0%,#3b82f6 100%); color:#fff;
           padding: 1.4rem 1.8rem; border-radius: 14px; margin-bottom: 1.2rem;}
    .hero h1 {margin:0; font-size:1.9rem; color:#fff;}
    .hero p {margin:.3rem 0 0 0; opacity:.9;}
    div[data-testid="stMetric"] {background:#f5f7fb; border:1px solid #e3e8f2; padding:.7rem 1rem;
           border-radius:12px;}
    </style>
    <div class="hero"><h1>📊 Анализ диаграмм из презентаций</h1>
    <p>Загрузите .pptx со столбчатыми диаграммами (100%-stacked) - приложение считает доли каналов
    по каждому столбцу и цифры под ними, а затем покажет аналитику.</p></div>
    """,
    unsafe_allow_html=True,
)

st.session_state.setdefault("results", {})
HAS_TESS = cd.HAS_TESSERACT
HAS_TEMPLATES = os.path.exists(cd.TEMPLATE_CACHE)

# ------------------------------------------------------------------ боковая панель
with st.sidebar:
    st.header("Загрузка")
    uploads = st.file_uploader("Презентации (.pptx)", type=["pptx"], accept_multiple_files=True)
    with_yolo = st.checkbox("Подключить YOLO-детекцию", value=False)
    read_labels = st.checkbox(
        "Сверять с напечатанными подписями (точнее, медленнее)", value=HAS_TESS, disabled=not HAS_TESS,
        help="Берёт значения, напечатанные на сегментах (например 18.2%), вместо измеренных по пикселям. "
             "Нужен установленный Tesseract.")
    if not HAS_TESS:
        pass
        # st.warning("Tesseract не найден: подписи читаться не будут (для PNG точность ±0,2 п.п.).")
    if not HAS_TEMPLATES:
        st.info("Файл digit_templates.npz не найден - при первом запуске PNG-презентации образцы цифр "
                "будут построены автоматически (около 2-4 минут, нужен Tesseract).")
    run = st.button("▶ Обработать", type="primary", use_container_width=True, disabled=not uploads)
    if st.session_state["results"]:
        if st.button("Очистить результаты", use_container_width=True):
            st.session_state["results"] = {}
            st.rerun()


# ------------------------------------------------------------------ обработка
def process_uploads(files):
    work = tempfile.mkdtemp(prefix="digitizer_")
    box = st.container()
    overall = box.progress(0.0, text="Подготовка…")
    detail = box.empty()
    used = set(st.session_state["results"])
    for k, f in enumerate(files):
        tag = os.path.splitext(f.name)[0][:25]
        if tag in used:
            tag = f"{tag[:21]}_{hashlib.md5(f.getvalue()).hexdigest()[:3]}"
        used.add(tag)
        path = os.path.join(work, f.name)
        with open(path, "wb") as fh:
            fh.write(f.getvalue())

        def cb(i, n, stage, _k=k, _name=f.name):
            frac = (_k + (i / n if n else 0)) / len(files)
            overall.progress(min(frac, 1.0), text=f"Файл {_k + 1} из {len(files)} · {_name}")
            detail.markdown(f"**{stage.capitalize()}:** обработано **{i}** из **{n}** слайдов")

        try:
            res = cd.analyze_presentation(path, work, tag, progress=cb, use_processes=False,
                                          read_labels=read_labels and HAS_TESS)
        except Exception as e:                                   # noqa: BLE001
            st.error(f"Не удалось обработать «{f.name}»: {e}")
            continue
        if res["wide"].empty:
            st.warning(f"В «{f.name}» не найдено подходящих столбчатых диаграмм.")
            continue
        st.session_state["results"][tag] = res
    overall.progress(1.0, text="Готово")
    detail.success(f"Обработано файлов: {len(st.session_state['results'])}")
    shutil.rmtree(work, ignore_errors=True)


if run and uploads:
    process_uploads(uploads)

results = st.session_state["results"]
if not results:
    st.info("👈 Загрузите презентацию в боковой панели и нажмите «Обработать».")
    st.stop()

all_wide = pd.concat([r["wide"] for r in results.values()], ignore_index=True)

# ------------------------------------------------------------------ вкладки
tab_over, tab_slide, tab_data = st.tabs(["📌 Обзор", "🔎 Слайд", "🗂 Данные и экспорт"])

# ---------- Обзор
with tab_over:
    n_bars = len(all_wide)
    reliable = all_wide["Цифры под столбцом надёжны"].mean() * 100
    q = an.quality_table(results)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Презентаций", len(results))
    c2.metric("Слайдов", all_wide[["Презентация", "Слайд"]].drop_duplicates().shape[0])
    c3.metric("Столбцов распознано", f"{n_bars:,}".replace(",", " "))
    c4.metric("Цифры под столбцами надёжны", f"{reliable:.1f}%")

    st.subheader("Что внутри")
    summ = (all_wide.groupby("Презентация")
            .agg(Слайдов=("Слайд", "nunique"), Столбцов=("№ столбца", "size"), Метод=("Метод", "first"))
            .reset_index())
    st.dataframe(summ, use_container_width=True, hide_index=True)

    st.subheader("Точность распознавания")
    st.caption("Независимые проверки: подписи на слайде против измерения, доля периода против "
               "средневзвешенного по месяцам, сумма значений месяцев против значения периода.")
    st.dataframe(q, use_container_width=True, hide_index=True)

# ---------- общий селектор слайда
def pick_slide(key):
    c1, c2 = st.columns([1, 3])
    tag = c1.selectbox("Презентация", list(results), key=f"tag_{key}")
    opts = an.slide_options(all_wide, tag)
    labels = [o[0] for o in opts]
    chosen = c2.selectbox("Слайд", labels, key=f"slide_{key}")
    return tag, dict(opts)[chosen]


# ---------- Слайд
with tab_slide:
    tag, slide = pick_slide("slide")
    months, periods = an.month_rows(all_wide, tag, slide)
    sub = pd.concat([months, periods])
    chans = an.channel_columns(sub)
    cmap = an.color_map(chans)
    order = list(months["Период"])

    st.markdown("#### Структура по месяцам, %")
    long = an.to_long(months, chans)
    fig = px.bar(long, x="Период", y="Доля, %", color="Канал", text="Доля, %",
                 category_orders={"Период": order, "Канал": chans}, color_discrete_map=cmap)
    fig.update_traces(texttemplate="%{text:.1f}", textposition="inside")
    fig.update_layout(barmode="stack", yaxis_range=[0, 100], uniformtext_minsize=8, uniformtext_mode="hide",
                      height=520, margin=dict(t=20, b=10), legend_title_text="")
    st.plotly_chart(fig, use_container_width=True)

    has_growth = "Рост к ПГ, %" in months and months["Рост к ПГ, %"].notna().any()
    if has_growth:
        left, right = st.container(), None
    else:
        left, right = st.columns(2)
    with left:
        st.markdown("#### Значение под столбцом")
        fv = px.bar(months, x="Период", y="Значение под столбцом", text="Значение под столбцом",
                    category_orders={"Период": order})
        fv.update_traces(texttemplate="%{text:,.0f}", marker_color="#3b82f6")
        fv.update_layout(height=320, margin=dict(t=10, b=10), xaxis_title=None)
        st.plotly_chart(fv, use_container_width=True)
    if right is not None:
        with right:
            st.markdown("#### Периоды (годовые столбцы)")
            lp = an.to_long(periods, chans)
            fp = px.bar(lp, x="Период", y="Доля, %", color="Канал", color_discrete_map=cmap,
                        category_orders={"Канал": chans})
            fp.update_layout(barmode="stack", height=320, margin=dict(t=10, b=10), showlegend=False,
                             xaxis_title=None)
            st.plotly_chart(fp, use_container_width=True)

    with st.expander("Таблица слайда"):
        st.dataframe(sub.dropna(axis=1, how="all"), use_container_width=True, hide_index=True)

# ---------- Данные и экспорт
with tab_data:
    tag = st.selectbox("Презентация", list(results), key="tag_data")
    df = results[tag]["wide"].dropna(axis=1, how="all")
    kinds = st.multiselect("Тип столбца", sorted(df["Тип столбца"].unique()),
                           default=sorted(df["Тип столбца"].unique()))
    view = df[df["Тип столбца"].isin(kinds)]
    st.dataframe(view, use_container_width=True, hide_index=True, height=480)
    d1, d2 = st.columns(2)
    d1.download_button("⬇ CSV (для русского Excel: «;» и запятая)", an.csv_bytes(view),
                       file_name=f"{tag}.csv", mime="text/csv", use_container_width=True)
    sig = tuple((t, len(r["wide"])) for t, r in results.items())
    if st.session_state.get("xlsx_sig") != sig:                       # Excel собираем только при изменении данных
        st.session_state["xlsx"] = an.excel_bytes(results)
        st.session_state["xlsx_sig"] = sig
    d2.download_button("⬇ Excel со всеми презентациями и проверками", st.session_state["xlsx"],
                       file_name="analysis_results.xlsx", use_container_width=True,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")