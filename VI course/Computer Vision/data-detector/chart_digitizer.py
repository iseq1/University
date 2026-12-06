# -*- coding: utf-8 -*-
"""
Распознавание столбчатых диаграмм (100%-stacked) из PowerPoint.

Два режима, выбираются автоматически по типу картинки на слайде:

  * PNG/JPG  -> растровый режим. Границы сегментов определяются с субпиксельной точностью
                (смешанный пиксель на границе раскладывается на доли соседних цветов).
                Для столбца высотой ~510 px это даёт погрешность ~0,1% вместо ±0,5-1%
                при простом подсчёте цветных пикселей.
  * EMF/WMF  -> векторный режим. Прямоугольники и подписи читаются прямо из метафайла
                (без пикселей), поэтому значения точные.

Что извлекается для каждого столбца:
  - доли сегментов (каналов) в %, суммирующиеся к 100
  - цифры под столбцом (абсолютное значение и, если есть, рост к прошлому году)

Запуск:
    python chart_digitizer.py презентация.pptx [выход.xlsx]
"""
import os
import re
import sys
import struct
from collections import defaultdict

import cv2
import numpy as np
import pandas as pd
from pptx import Presentation
from scipy.optimize import nnls

try:
    import pytesseract
except ImportError:  # OCR нужен только для цифр под столбцами в PNG
    pytesseract = None


def find_tesseract():
    """Ищет Tesseract: PATH, стандартные папки Windows, TESSERACT_CMD. Возвращает True, если он работает."""
    if pytesseract is None:
        return False
    import shutil
    cands = [os.environ.get("TESSERACT_CMD"), shutil.which("tesseract"),
             r"C:\Program Files\Tesseract-OCR\tesseract.exe",
             r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
             os.path.expanduser(r"~\AppData\Local\Programs\Tesseract-OCR\tesseract.exe"),
             os.path.expanduser(r"~\Tesseract-OCR\tesseract.exe"),
             "/usr/bin/tesseract", "/usr/local/bin/tesseract", "/opt/homebrew/bin/tesseract"]
    for c in cands:
        if c and os.path.exists(c):
            pytesseract.pytesseract.tesseract_cmd = c
            try:
                pytesseract.get_tesseract_version()
                return True
            except Exception:
                continue
    try:
        pytesseract.get_tesseract_version()   # вдруг уже настроен
        return True
    except Exception:
        return False


HAS_TESSERACT = find_tesseract()


# ----------------------------------------------------------------------------
# 1. Извлечение картинок из pptx
# ----------------------------------------------------------------------------
def extract_images_from_pptx(presentation_path, output_folder="extracted_images"):
    """Сохраняет картинки слайдов. Возвращает список (номер_слайда, путь)."""
    os.makedirs(output_folder, exist_ok=True)
    prs = Presentation(presentation_path)
    result = []
    for slide_number, slide in enumerate(prs.slides, 1):
        k = 0
        for shape in slide.shapes:
            if hasattr(shape, "image"):
                k += 1
                ext = shape.image.ext
                path = os.path.join(output_folder, f"slide_{slide_number}_image_{k}.{ext}")
                with open(path, "wb") as f:
                    f.write(shape.image.blob)
                result.append((slide_number, path))
    print(f"Извлечено {len(result)} изображений в '{output_folder}'")
    return result


# ----------------------------------------------------------------------------
# 2. Векторный режим (EMF)
# ----------------------------------------------------------------------------
def _mat_mul(a, b):
    a11, a12, a21, a22, ax, ay = a
    b11, b12, b21, b22, bx, by = b
    return (a11 * b11 + a12 * b21, a11 * b12 + a12 * b22,
            a21 * b11 + a22 * b21, a21 * b12 + a22 * b22,
            ax * b11 + ay * b21 + bx, ax * b12 + ay * b22 + by)


def parse_emf(path):
    """Достаёт из EMF залитые прямоугольники (с цветом) и текстовые подписи."""
    d = open(path, "rb").read()
    off, objs = 0, {}
    brush, font, textcol = None, None, (0, 0, 0)
    xf = (1, 0, 0, 1, 0, 0)
    rects, texts = [], []
    while off < len(d):
        t, sz = struct.unpack_from("<II", d, off)
        if sz == 0:
            break
        b = d[off + 8: off + sz]
        if t == 39:                                   # CREATEBRUSHINDIRECT
            ih, _style, col, _h = struct.unpack_from("<IIII", b, 0)
            objs[ih] = ("brush", (col & 255, (col >> 8) & 255, (col >> 16) & 255))
        elif t == 82:                                 # EXTCREATEFONTINDIRECTW
            ih = struct.unpack_from("<I", b, 0)[0]
            objs[ih] = ("font", abs(struct.unpack_from("<i", b, 4)[0]))
        elif t == 37:                                 # SELECTOBJECT
            o = objs.get(struct.unpack_from("<I", b, 0)[0])
            if o and o[0] == "brush":
                brush = o[1]
            elif o and o[0] == "font":
                font = o[1]
        elif t == 24:                                 # SETTEXTCOLOR
            col = struct.unpack_from("<I", b, 0)[0]
            textcol = (col & 255, (col >> 8) & 255, (col >> 16) & 255)
        elif t == 35:                                 # SETWORLDTRANSFORM
            xf = struct.unpack_from("<ffffff", b, 0)
        elif t == 36:                                 # MODIFYWORLDTRANSFORM
            m = struct.unpack_from("<ffffff", b, 0)
            mode = struct.unpack_from("<I", b, 24)[0]
            xf = {1: (1, 0, 0, 1, 0, 0), 2: _mat_mul(m, xf), 3: _mat_mul(xf, m), 4: m}.get(mode, xf)
        elif t == 86 and brush is not None:           # POLYGON16 (прямоугольники столбцов)
            n = struct.unpack_from("<I", b, 16)[0]
            pts = [struct.unpack_from("<hh", b, 20 + 4 * i) for i in range(n)]
            X = [p[0] * xf[0] + p[1] * xf[2] + xf[4] for p in pts]
            Y = [p[0] * xf[1] + p[1] * xf[3] + xf[5] for p in pts]
            rects.append((min(X), min(Y), max(X), max(Y), brush))
        elif t == 84:                                 # EXTTEXTOUTW
            rx, ry, nch, offs = struct.unpack_from("<iiII", b, 28)
            s = d[off + offs: off + offs + 2 * nch].decode("utf-16le", "replace")
            texts.append({"s": s, "x": rx, "y": ry, "size": font or 10, "color": textcol})
        off += sz
    # убираем дубли (каждый прямоугольник рисуется дважды: заливка и контур)
    uniq, seen = [], set()
    for r in rects:
        key = tuple(round(v, 1) for v in r[:4]) + (r[4],)
        if key not in seen:
            seen.add(key)
            uniq.append(r)
    return uniq, texts


def _num(s):
    """'23,9' -> 23.9 ; '5.296' (разделитель тысяч) -> 5296"""
    s = s.strip().replace("−", "-")
    if re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s):
        return float(s.replace(".", ""))
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def digitize_emf(path):
    rects, texts = parse_emf(path)
    # --- легенда: маленькие квадраты одного размера и текст справа от них
    sq = [r for r in rects if 8 < r[2] - r[0] < 12 and 8 < r[3] - r[1] < 12 and r[4] != (255, 255, 255)]
    legend = {}
    for r in sorted(sq, key=lambda r: r[1]):
        cy = (r[1] + r[3]) / 2
        cand = [t for t in texts if t["x"] > r[2] and t["x"] - r[2] < 20 and abs((t["y"] - t["size"] * 0.35) - cy) < 7]
        if cand:
            legend[r[4]] = min(cand, key=lambda t: abs(t["y"] - t["size"] * 0.35 - cy))["s"]
    # --- столбцы: группы прямоугольников с одинаковым x-диапазоном
    groups = defaultdict(list)
    for r in rects:
        if r[2] - r[0] > 20 and r[4] in legend:
            groups[(round(r[0], 0), round(r[2], 0))].append(r)
    bars = []
    for (x0, x1), rs in sorted(groups.items()):
        if len(rs) < 2:
            continue
        rs = sorted(rs, key=lambda r: (r[1] + r[3]) / 2)
        top, bottom = rs[0][1], rs[-1][3]
        # граница между соседями = середина зазора/нахлёста (гасит артефакты обводки)
        edges = [top] + [(rs[i][3] + rs[i + 1][1]) / 2 for i in range(len(rs) - 1)] + [bottom]
        total = bottom - top
        segs = []
        for i, r in enumerate(rs):
            segs.append({"name": color_name(r[4]), "color": r[4], "y0": edges[i], "y1": edges[i + 1],
                         "pct_geom": (edges[i + 1] - edges[i]) / total * 100})
        bars.append({"x0": min(r[0] for r in rs), "x1": max(r[2] for r in rs), "segs": segs})
    if not bars:
        return None
    # отбрасываем «столбцы» роста (горизонтальные плашки справа): у настоящих столбцов
    # общее основание и почти одинаковая полная высота
    heights = sorted(b["segs"][-1]["y1"] - b["segs"][0]["y0"] for b in bars)
    bottoms = sorted(b["segs"][-1]["y1"] for b in bars)
    h_med, b_med = heights[len(heights) // 2], bottoms[len(bottoms) // 2]
    bars = [b for b in bars if abs(b["segs"][-1]["y1"] - b_med) < 3
            and abs((b["segs"][-1]["y1"] - b["segs"][0]["y0"]) - h_med) < 0.08 * h_med]
    # --- подписи внутри сегментов (значения с запятой) -> точные значения вместо геометрии
    for t in texts:
        if re.fullmatch(r"\d{1,3},\d", t["s"]):
            cx = t["x"] + len(t["s"]) * t["size"] * 0.28
            cy = t["y"] - t["size"] * 0.35
            for b in bars:
                if b["x0"] - 1 <= cx <= b["x1"] + 1:
                    for s in b["segs"]:
                        if s["y0"] - 0.5 <= cy <= s["y1"] + 0.5 and "pct_label" not in s:
                            s["pct_label"] = _num(t["s"])
    # --- подписи месяцев / цифры под столбцами (без привязки к размеру шрифта и координатам)
    def near_bar(t, w_per_char):
        cx = t["x"] + len(t["s"]) * w_per_char / 2
        for b in bars:
            if b["x0"] - 3 <= cx <= b["x1"] + 3:
                return b
        return None

    MON = r"[A-Z][a-z]{2} \d\d"
    for t in texts:                                   # 'Dec 22' (над или под столбцом)
        if re.fullmatch(MON, t["s"]):
            b = near_bar(t, t["size"] * 0.5)
            if b is not None:
                b["label"] = t["s"]
    # двухстрочные подписи годовых столбцов: 'Jan 23-' + 'Dec 23'
    for t in texts:
        if re.fullmatch(MON + "-", t["s"]):
            b = near_bar(t, t["size"] * 0.5)
            t2 = [u for u in texts if re.fullmatch(MON, u["s"]) and u["size"] == t["size"]
                  and 4 < abs(u["y"] - t["y"]) < 20 and abs(u["x"] - t["x"]) < 8]
            if b is not None and t2:
                b["label"] = t["s"] + min(t2, key=lambda u: abs(u["y"] - t["y"]))["s"]
    # число под столбцом: ближайшая под основанием строка чисел
    base = max(b["segs"][-1]["y1"] for b in bars)
    num_pat = r"-?\d{1,3}(\.\d{3})+|-?\d+"
    below = [t for t in texts if re.fullmatch(num_pat, t["s"]) and t["y"] > base + 3]
    for t in sorted(below, key=lambda t: t["y"]):
        b = near_bar(t, t["size"] * 0.55)
        if b is not None and "abs" not in b:
            b["abs"] = _num(t["s"])
    # --- заголовки слайда
    head = sorted([t for t in texts if 95 < t["y"] < 135 and t["size"] == 13], key=lambda t: (t["y"], t["x"]))
    if not head:
        top = min(b["segs"][0]["y0"] for b in bars)
        head = sorted([t for t in texts if t["y"] < top - 5 and t["size"] >= 13
                       and not re.fullmatch(MON + "-?", t["s"])], key=lambda t: (t["y"], t["x"]))
    meta = [t["s"] for t in head]
    # тип столбца: ширина ~43.8 -> месяц, ~42.3 и расположен левее легенды -> период
    legend_x = min(r[0] for r in sq)
    for b in bars:
        b["kind"] = "Период" if b["x1"] < legend_x else "Месяц"
    return {"bars": bars, "meta": meta, "legend": [color_name(c) for c in legend]}


# ----------------------------------------------------------------------------
# 3. Растровый режим (PNG)
# ----------------------------------------------------------------------------
PALETTE = [  # порядок сверху вниз = порядок легенды; вместо названий каналов - названия цветов
    ("жёлтый", (254, 203, 82)),
    ("розовый", (255, 151, 255)),
    ("светло-зелёный", (182, 232, 128)),
    ("малиновый", (255, 102, 146)),
    ("голубой", (25, 211, 243)),
    ("оранжевый", (255, 161, 90)),
    ("фиолетовый", (171, 99, 250)),
    ("бирюзовый", (0, 204, 150)),
    ("красный", (239, 85, 59)),
    ("синий", (99, 110, 250)),
]
# цвета векторных (EMF) презентаций
EMF_COLORS = [
    ("красный", (255, 0, 0)), ("жёлтый", (255, 204, 102)), ("розовый", (255, 153, 255)),
    ("пурпурный", (125, 0, 125)), ("синий", (67, 104, 189)), ("бирюзовый", (84, 185, 177)),
    ("тёмно-зелёный", (0, 125, 80)), ("светло-зелёный", (146, 208, 80)),
    ("тёмно-голубой", (0, 112, 192)), ("светло-голубой", (183, 222, 232)), ("серый", (170, 170, 180)),
]
# имя цвета -> RGB (для раскраски графиков)
NAMED_COLORS = {n: c for n, c in PALETTE}
NAMED_COLORS.update({n: c for n, c in EMF_COLORS if n not in NAMED_COLORS})
_REF = [("красный", (230, 30, 30)), ("оранжевый", (255, 140, 0)), ("жёлтый", (250, 210, 60)),
        ("светло-зелёный", (150, 210, 90)), ("зелёный", (40, 160, 70)), ("тёмно-зелёный", (0, 100, 60)),
        ("бирюзовый", (30, 190, 170)), ("голубой", (40, 190, 235)), ("светло-голубой", (190, 225, 235)),
        ("синий", (60, 90, 200)), ("тёмно-синий", (20, 40, 120)), ("фиолетовый", (150, 90, 230)),
        ("пурпурный", (125, 0, 125)), ("розовый", (255, 150, 255)), ("малиновый", (255, 100, 145)),
        ("коричневый", (140, 90, 50)), ("серый", (150, 150, 150)), ("чёрный", (20, 20, 20)),
        ("белый", (245, 245, 245))]


def color_name(rgb):
    """Русское название цвета: точное для известных цветов, иначе ближайшее по расстоянию."""
    rgb = tuple(int(v) for v in rgb)
    for n, c in list(PALETTE) + EMF_COLORS:
        if all(abs(a - b) <= 6 for a, b in zip(rgb, c)):
            return n
    return min(_REF, key=lambda nc: sum((a - b) ** 2 for a, b in zip(rgb, nc[1])))[0]
PAL = np.array([c for _, c in PALETTE], dtype=float)
PURE_TOL = 30.0
READ_LABELS = True      # читать напечатанные подписи в сегментах и брать их вместо измерения (точнее)
MIN_SEG_PX = 0.4        # сегменты тоньше ~0,08% считаем отсутствующими


def _unmix(px, cand):
    """Доли цветов-кандидатов в смешанном пикселе (NNLS, сумма долей = 1)."""
    A = PAL[cand].T
    lam = 200.0
    A2 = np.vstack([A, lam * np.ones(len(cand))])
    y2 = np.concatenate([px, [lam]])
    w, _ = nnls(A2, y2)
    s = w.sum()
    return w / s if s > 0 else w


def column_heights(col, y_lo, y_hi):
    """
    Высоты сегментов (в пикселях, дробные) по одному вертикальному срезу.
    Чистые пиксели считаются целиком; пиксели на границе раскладываются на соседние цвета.
    """
    seg = col[y_lo:y_hi].astype(float)
    d = np.linalg.norm(seg[:, None, :] - PAL[None, :, :], axis=2)
    idx = d.argmin(axis=1)
    pure = d.min(axis=1) < PURE_TOL
    white = (np.linalg.norm(seg - 255, axis=1) < 12) & ~pure
    kind = np.where(pure, idx, np.where(white, -1, -2))          # -1 фон, -2 смесь
    h = np.zeros(len(PAL))
    n = len(kind)
    # чистые пиксели
    for i in range(len(PAL)):
        h[i] += (kind == i).sum()
    # смешанные пиксели: ищем ближайшие чистые/фоновые соседи сверху и снизу
    i = 0
    while i < n:
        if kind[i] != -2:
            i += 1
            continue
        j = i
        while j < n and kind[j] == -2:
            j += 1
        up = kind[i - 1] if i > 0 else -1
        dn = kind[j] if j < n else -1
        if up >= 0 and dn >= 0:
            lo, hi = min(up, dn), max(up, dn)
            cand = list(range(lo, hi + 1)) if up <= dn else [up, dn]
        elif up >= 0:
            cand = [up]
        elif dn >= 0:
            cand = [dn]
        else:
            cand = None
        if cand:
            for p in range(i, j):
                if up < 0 or dn < 0:                                # край столбца: цвет + фон
                    col_ = PAL[cand[0]]
                    bg = np.array([255.0, 255.0, 255.0])
                    v = seg[p] - bg
                    u = col_ - bg
                    f = float(np.clip(v @ u / (u @ u), 0, 1))
                    h[cand[0]] += f
                else:
                    w = _unmix(seg[p], cand)
                    for c, wc in zip(cand, w):
                        h[c] += wc
        i = j
    return h


def find_bars(img_rgb):
    """Находит столбцы на 100%-диаграмме: колонки, почти целиком состоящие из цветов палитры."""
    H, W, _ = img_rgb.shape
    flat = img_rgb.reshape(-1, 3).astype(np.float32)
    d = np.full(flat.shape[0], np.inf, dtype=np.float32)
    for c in PAL.astype(np.float32):                 # по одному цвету: без гигантского массива в памяти
        np.minimum(d, np.sqrt(((flat - c) ** 2).sum(axis=1)), out=d)
    d = d.reshape(H, W)
    pure = d < PURE_TOL
    cnt = pure.sum(axis=0)
    thr = 0.8 * cnt.max()
    cols = cnt > thr
    bars, x = [], 0
    while x < W:
        if cols[x]:
            x0 = x
            while x < W and cols[x]:
                x += 1
            if x - x0 >= 40:
                bars.append((x0, x))
        else:
            x += 1
    return bars, pure


def measure_bar(img_rgb, x0, x1, pure):
    xc = x0 + 5
    ys = np.where(pure[:, xc])[0]
    y_lo, y_hi = max(0, ys.min() - 4), min(img_rgb.shape[0], ys.max() + 5)
    xs = list(range(x0 + 3, x0 + 10)) + list(range(x1 - 10, x1 - 3))
    hs = np.array([column_heights(img_rgb[:, x], y_lo, y_hi) for x in xs])
    tot = hs.sum(axis=1)
    keep = np.abs(tot - np.median(tot)) < 1.5
    h = np.median(hs[keep], axis=0)
    return h, (y_lo, y_hi)


def _ocr_digits(gray, scale, cfg):
    g = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    b = cv2.copyMakeBorder(b, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    return pytesseract.image_to_string(b, config=cfg).strip()


# --- Распознавание цифр под столбцами по шаблонам глифов -------------------------------
# Tesseract на таком мелком шрифте (8 px) путает 5/9, теряет цифры и знак минус, а при
# голосовании по масштабам иногда единогласно ошибается. Все цифры напечатаны одним шрифтом,
# поэтому надёжнее сравнивать каждый глиф с эталонами. Эталоны строятся автоматически из
# первых слайдов (по прочтениям, где Tesseract на 4 масштабах дал одинаковый результат и
# число глифов совпало), затем выбросы отбрасываются.
GW, GH = 8, 12
# в ноутбуке __file__ не определён - тогда кэш лежит в текущей папке
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
TEMPLATE_CACHE = os.path.join(_HERE, "digit_templates.npz")


def number_bands(gray, y_bottom):
    """Горизонтальные полосы с текстом под диаграммой (значение и рост)."""
    H = gray.shape[0]
    dark = (gray[y_bottom + 12:H, 200:1270] < 110).sum(axis=1)
    y, bands = 0, []
    while y < len(dark):
        if dark[y] > 0:
            y0 = y
            while y < len(dark) and dark[y] > 0:
                y += 1
            if y - y0 >= 5:
                bands.append((y0 + y_bottom + 12, y + y_bottom + 12))
        else:
            y += 1
    return bands[:2]


def _cell_ink(gray, ya, yb, x0, x1):
    crop = gray[ya:yb, max(0, x0 - 2):x1 + 2].astype(float)
    bg = np.percentile(crop, 90)
    return np.clip((bg - crop) / max(bg - 70, 1), 0, 1)


def _split_glyphs(ink, T=None):
    """
    Границы глифов. Одиночные считаются по пробелам между колонками. Слипшиеся глифы
    (ширина > 7 px) режутся динамическим программированием: выбирается такая последовательность
    разрезов, при которой сумма расстояний каждого куска до ближайшего образца минимальна.
    Без образцов (T=None, этап обучения) режем по минимуму «чернил».
    """
    cols = (ink > 0.35).any(axis=0)
    prof = ink.sum(axis=0)
    runs, x = [], 0
    while x < len(cols):
        if cols[x]:
            a = x
            while x < len(cols) and cols[x]:
                x += 1
            runs.append((a, x))
        else:
            x += 1
    out = []
    Xn = None
    if T is not None:
        Xn = T[0] / (np.linalg.norm(T[0], axis=1, keepdims=True) + 1e-9)
    for a, b in runs:
        w = b - a
        if w <= 7:
            out.append((a, b))
            continue
        if Xn is None:
            n = max(2, int(round(w / 6.2)))
            cuts, last = [], a
            for k in range(1, n):
                ideal = a + k * w / n
                lo, hi = int(max(last + 3, ideal - 2)), int(min(b - 3, ideal + 3))
                c = lo + int(np.argmin(prof[lo:hi + 1])) if hi >= lo else int(ideal)
                cuts.append(c)
                last = c
            edges = [a] + cuts + [b]
            out += [(edges[i], edges[i + 1]) for i in range(n)]
            continue
        cache = {}

        def cost(i, j):
            if (i, j) not in cache:
                v = _glyph_vec(ink, i, j)
                cache[(i, j)] = float((1 - Xn @ (v / (np.linalg.norm(v) + 1e-9))).min())
            return cache[(i, j)]

        INF = 1e9
        best = {a: (0.0, None)}
        for j in range(a + 3, b + 1):
            cand = [(best[i][0] + cost(i, j), i) for i in range(max(a, j - 8), j - 2) if i in best]
            if cand:
                best[j] = min(cand)
        if b not in best:                                  # запасной вариант
            out.append((a, b))
            continue
        seg, j = [], b
        while j != a:
            i = best[j][1]
            seg.append((i, j))
            j = i
        out += seg[::-1]
    return out


def _glyph_vec(ink, a, b):
    g = ink[:, max(0, a - 1):b + 1]
    return cv2.resize(g, (GW, GH), interpolation=cv2.INTER_AREA).flatten()


def _number_rows(img):
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bx, pure = find_bars(rgb)
    ys = np.where(pure[:, bx[0][0] + 5])[0]
    return gray, rgb, bx, pure, number_bands(gray, ys.max())


def build_digit_templates(png_paths, max_slides=24):
    """
    Собирает образцы глифов по первым слайдам: берутся только ячейки, где Tesseract на четырёх
    масштабах выдал одинаковую строку и число глифов совпало с её длиной.
    Возвращает (X, y): векторы глифов и их метки.
    """
    X, y = [], []
    cfg = "--psm 7 -c tessedit_char_whitelist=-0123456789."
    for path in png_paths[:max_slides]:
        img = cv2.imread(path)
        gray, rgb, bx, pure, bands = _number_rows(img)
        for ya, yb in bands:
            for x0, x1 in bx:
                ink = _cell_ink(gray, ya, yb + 1, x0, x1)
                runs = _split_glyphs(ink)
                crop = gray[ya - 3:yb + 3, x0 - 2:x1 + 2]
                reads = [_ocr_digits(crop, sc, cfg) for sc in (4, 5, 6, 8)]
                if len(set(reads)) == 1 and reads[0] and len(reads[0]) == len(runs):
                    for ch, (a, b) in zip(reads[0], runs):
                        X.append(_glyph_vec(ink, a, b))
                        y.append(ch)
    missing = [c for c in "-0123456789" if c not in set(y)]
    if missing:
        raise RuntimeError(f"Не нашлось образцов для символов: {missing}")
    return np.array(X, dtype=np.float32), np.array(y)


def load_digit_templates(png_paths):
    if os.path.exists(TEMPLATE_CACHE):
        z = np.load(TEMPLATE_CACHE)
        return z["X"].astype(np.float32), z["y"]
    X, y = build_digit_templates(png_paths)
    np.savez_compressed(TEMPLATE_CACHE, X=X, y=y)
    return X, y


def read_number_cell(gray, ya, yb, x0, x1, T):
    """
    Классификатор глифов: ближайший сосед по косинусной близости.
    Ячейка считается надёжной, если для каждого глифа лучший чужой класс заметно дальше своего.
    """
    X, y = T
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    ink = _cell_ink(gray, ya, yb + 1, x0, x1)
    runs = _split_glyphs(ink, T)
    if not runs:
        return "", False
    chars, ok = [], True
    for a, b in runs:
        v = _glyph_vec(ink, a, b)
        d = 1 - Xn @ (v / (np.linalg.norm(v) + 1e-9))
        i = int(np.argmin(d))
        best = y[i]
        other = d[y != best].min()
        chars.append(str(best))
        if other < 1.6 * d[i] and other - d[i] < 0.02:
            ok = False
    txt = "".join(chars)
    return txt, ok and re.fullmatch(r"-?\d+", txt) is not None


def ocr_segment_label(img_rgb, x0, x1, ya, yb, color):
    """
    Печатная подпись '18.2%' внутри сегмента. Текст отделяется от фона не по яркости,
    а по расстоянию до цвета самого сегмента - так работает и на жёлтом, и на синем фоне.
    """
    cy = (ya + yb) / 2
    y0, y1 = int(round(cy - 9)), int(round(cy + 9))
    crop = img_rgb[y0:y1, x0 + 6:x1 - 6].astype(float)
    dist = np.linalg.norm(crop - np.array(color, float), axis=2)
    if (dist > 70).sum() < 15:
        return None
    g = (255 * (1 - np.clip(dist / 160, 0, 1))).astype(np.uint8)
    g = cv2.resize(g, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
    g = cv2.copyMakeBorder(g, 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    s = pytesseract.image_to_string(g, config="--psm 7 -c tessedit_char_whitelist=0123456789.%").strip()
    m = re.fullmatch(r"(\d{1,3}\.\d)%", s)
    return float(m.group(1)) if m else None


def _label_image(img_rgb, b, s):
    """Картинка подписи сегмента для OCR (текст отделяется по расстоянию до цвета сегмента)."""
    cy = (s["y0"] + s["y1"]) / 2
    y0, y1 = int(round(cy - 9)), int(round(cy + 9))
    crop = img_rgb[y0:y1, b["x0"] + 6:b["x1"] - 6].astype(float)
    dist = np.linalg.norm(crop - np.array(s["color"], float), axis=2)
    if (dist > 70).sum() < 15:
        return None
    g = (255 * (1 - np.clip(dist / 160, 0, 1))).astype(np.uint8)
    g = cv2.resize(g, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
    return cv2.copyMakeBorder(g, 10, 10, 20, 20, cv2.BORDER_CONSTANT, value=255)


def read_segment_labels(img_rgb, bars, tol=0.4):
    """
    Читает печатные подписи '18.2%' внутри сегментов. Все подписи слайда склеиваются в одно
    изображение (один вызов Tesseract вместо ~90). Значение принимается, только если оно
    отличается от измеренного не более чем на tol п.п.; остальные перечитываются по одной.
    """
    cfg = "--psm {} -c tessedit_char_whitelist=0123456789.%"
    items = []
    for b in bars:
        for s in b["segs"]:
            if s["y1"] - s["y0"] >= 16:
                g = _label_image(img_rgb, b, s)
                if g is not None:
                    items.append((s, g))
    if not items:
        return
    W = max(g.shape[1] for _, g in items)
    comp = np.vstack([cv2.copyMakeBorder(g, 0, 0, 0, W - g.shape[1], cv2.BORDER_CONSTANT, value=255)
                      for _, g in items])
    lines = [l.strip() for l in pytesseract.image_to_string(comp, config=cfg.format(6)).split("\n") if l.strip()]
    pat = re.compile(r"(\d{1,3}\.\d)%")
    done = set()
    if len(lines) == len(items):                          # строки совпали с подписями 1:1
        for k, ((s, _), line) in enumerate(zip(items, lines)):
            m = pat.fullmatch(line)
            if m and abs(float(m.group(1)) - s["pct_geom"]) <= tol:
                s["pct_label"] = float(m.group(1))
                done.add(k)
    for k, (s, g) in enumerate(items):                     # остальные - по одной
        if k in done:
            continue
        m = pat.fullmatch(pytesseract.image_to_string(g, config=cfg.format(7)).strip())
        if m and abs(float(m.group(1)) - s["pct_geom"]) <= tol:
            s["pct_label"] = float(m.group(1))


def digitize_png(path, use_ocr=True, templates=None):
    img = cv2.imread(path)
    if img is None:
        return None
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    bars_x, pure = find_bars(rgb)
    if not bars_x:
        return None
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    H = gray.shape[0]
    # полосы с цифрами под диаграммой
    y_bottom = 0
    bars = []
    for x0, x1 in bars_x:
        h, (y_lo, y_hi) = measure_bar(rgb, x0, x1, pure)
        h = np.where(h < MIN_SEG_PX, 0.0, h)          # фантомы от смешанных пикселей
        tot = h.sum()
        segs = []
        ycur = None
        ys = np.where(pure[:, x0 + 5])[0]
        ycur = ys.min() - 0.0
        for i, (name, color) in enumerate(PALETTE):
            if h[i] > 0:
                segs.append({"name": name, "color": color, "y0": ycur, "y1": ycur + h[i],
                             "pct_geom": h[i] / tot * 100})
                ycur += h[i]
        y_bottom = max(y_bottom, ys.max())
        bars.append({"x0": x0, "x1": x1, "segs": segs, "total_px": tot})
    # тип столбца: первый кластер = месяцы, остальные (после разрыва > 20 px) = периоды
    cluster, prev = 0, None
    for b in bars:
        if prev is not None and b["x0"] - prev > 20:
            cluster += 1
        b["kind"] = "Месяц" if cluster == 0 else "Период"
        prev = b["x1"]
    # печатные подписи в сегментах
    if use_ocr and READ_LABELS and HAS_TESSERACT:
        read_segment_labels(rgb, bars)
    # цифры под столбцами (шаблонное распознавание глифов)
    if templates is not None:
        for ri, (ya, yb) in enumerate(number_bands(gray, y_bottom)):
            key = "abs" if ri == 0 else "growth"
            for b in bars:
                txt, ok = read_number_cell(gray, ya, yb, b["x0"], b["x1"], templates)
                b[key] = float(txt) if re.fullmatch(r"-?\d+", txt or "") else None
                b[key + "_ok"] = ok
    # заголовок слайда (OCR)
    meta = []
    if use_ocr and HAS_TESSERACT:
        for (xa, xb) in ((0, 700), (1150, 1392)):
            g = gray[62:90, xa:xb]
            g = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
            _, bb = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            meta.append(pytesseract.image_to_string(bb, config="--psm 7").strip())
    return {"bars": bars, "meta": meta, "legend": [n for n, _ in PALETTE]}


# ----------------------------------------------------------------------------
# 4. Объединение, проверки, Excel
# ----------------------------------------------------------------------------
MONTHS_PNG = ["July 2024", "August 2024", "September 2024", "October 2024", "November 2024",
              "December 2024", "January 2025", "February 2025", "March 2025", "April 2025",
              "May 2025", "June 2025", "July 2025"]
PERIODS_PNG = ["January 2024 - July 2024", "January 2025 - July 2025"]


def snap(seg, tol=0.4):
    """Если печатное значение близко к измеренному - берём печатное (оно точнее), иначе измеренное."""
    g, lab = seg["pct_geom"], seg.get("pct_label")
    if lab is not None and abs(lab - g) <= tol:
        return lab, "подпись"
    return g, "геометрия"


MONTH_IDX = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _parse_ym(text):
    """'Jan 24' / 'July 2025' -> (2025, 7)"""
    m = re.search(r"([A-Za-z]{3})[a-z]*\.?\s+(\d{2,4})", text)
    if not m or m.group(1).lower() not in MONTH_IDX:
        return None
    y = int(m.group(2))
    return (y + 2000 if y < 100 else y, MONTH_IDX[m.group(1).lower()])


def _parse_period(label):
    parts = re.split(r"\s*-\s*(?=[A-Za-z])", label)
    if len(parts) != 2:
        return None
    a, b = _parse_ym(parts[0] if re.search(r"\d", parts[0]) else parts[0] + " " + parts[1][-4:]), _parse_ym(parts[1])
    return (a, b) if a and b else None


def aggregate_crosscheck(wide, tag):
    """
    Независимая проверка: доля канала в столбце-периоде = средневзвешенное (по значениям под
    столбцами) долей месяцев этого периода. Если оба измерения верны, расхождение ~0.
    """
    out = []
    df = pd.DataFrame([w for w in wide if w["Презентация"] == tag])
    if df.empty:
        return out
    skip = {"Презентация", "Слайд", "Заголовок", "Тип столбца", "№ столбца", "Период", "Метод",
            "Значение под столбцом", "Рост к ПГ, %", "Сумма долей, %", "Цифры под столбцом надёжны"}
    chan_cols = [c for c in df.columns if c not in skip]
    for slide, g in df.groupby("Слайд"):
        months = g[g["Тип столбца"] == "Месяц"].copy()
        months["ym"] = months["Период"].map(_parse_ym)
        for _, per in g[g["Тип столбца"] == "Период"].iterrows():
            rng = _parse_period(str(per["Период"]))
            if not rng:
                continue
            sub = months[months["ym"].map(lambda v: v is not None and rng[0] <= v <= rng[1])]
            n_expected = (rng[1][0] - rng[0][0]) * 12 + rng[1][1] - rng[0][1] + 1
            if len(sub) != n_expected:                       # период шире, чем нарисованные месяцы
                continue
            w = sub["Значение под столбцом"].astype(float)
            if w.isna().any() or w.sum() == 0:
                continue
            for c in chan_cols:
                exp = (sub[c].fillna(0).astype(float) * w).sum() / w.sum()
                got = per[c]
                got = 0.0 if pd.isna(got) else float(got)
                out.append({"Презентация": tag, "Слайд": slide, "Период": per["Период"], "Канал": c,
                            "Из месяцев, %": exp, "В столбце периода, %": got, "Откл., п.п.": got - exp})
    return out


def abs_sum_check(wide, tag):
    """Сумма значений под месяцами периода должна совпасть со значением под столбцом периода (±округление)."""
    out = []
    df = pd.DataFrame([w for w in wide if w["Презентация"] == tag])
    for slide, g in df.groupby("Слайд"):
        months = g[g["Тип столбца"] == "Месяц"].copy()
        months["ym"] = months["Период"].map(_parse_ym)
        for _, per in g[g["Тип столбца"] == "Период"].iterrows():
            rng = _parse_period(str(per["Период"]))
            if not rng or pd.isna(per["Значение под столбцом"]):
                continue
            sub = months[months["ym"].map(lambda v: v is not None and rng[0] <= v <= rng[1])]
            if len(sub) != (rng[1][0] - rng[0][0]) * 12 + rng[1][1] - rng[0][1] + 1:
                continue
            ssum = sub["Значение под столбцом"].astype(float).sum()
            out.append({"Презентация": tag, "Слайд": slide, "Период": per["Период"],
                        "Σ значений месяцев": ssum, "Значение в столбце периода": per["Значение под столбцом"],
                        "Разница": ssum - per["Значение под столбцом"]})
    return out


def build_excel(wide, long_, checks, cross, sums, out_path, csv_prefix=None, csv_sep=";", csv_decimal=","):
    df_w = pd.DataFrame(wide)
    meta_cols = {"Презентация", "Слайд", "Заголовок", "Тип столбца", "№ столбца", "Период", "Метод",
                 "Значение под столбцом", "Рост к ПГ, %", "Сумма долей, %", "Цифры под столбцом надёжны"}
    base = ["Слайд", "Заголовок", "Тип столбца", "№ столбца", "Период", "Значение под столбцом", "Рост к ПГ, %"]
    df_l, df_c, df_x, df_s = (pd.DataFrame(v) for v in (long_, checks, cross, sums))
    with pd.ExcelWriter(out_path, engine="openpyxl") as xw:
        stat = []
        for tag, g in df_w.groupby("Презентация", sort=False):
            chans = []
            for c in g.columns:                                   # порядок каналов как в легенде слайда
                if c not in meta_cols and g[c].notna().any() and c not in chans:
                    chans.append(c)
            order = [n for n, _ in PALETTE]
            if all(c in order for c in chans):                    # PNG: порядок как в легенде
                chans = sorted(chans, key=order.index)
            cols = base + chans + ["Сумма долей, %", "Цифры под столбцом надёжны", "Метод"]
            if g["Рост к ПГ, %"].isna().all():
                cols.remove("Рост к ПГ, %")
            if csv_prefix:                                        # CSV: utf-8-sig, чтобы Excel открыл кириллицу
                safe = re.sub(r"[^\w.-]", "_", tag)
                g[cols].to_csv(f"{csv_prefix}_{safe}.csv", index=False, sep=csv_sep,
                               decimal=csv_decimal, encoding="utf-8-sig")
            g[cols].to_excel(xw, sheet_name=re.sub(r"[\[\]:*?/\\]", "_", tag)[:31], index=False)
            for name, d, col in (("Напечатанные подписи vs измерение, п.п.", df_c, "Откл., п.п."),
                                 ("Период vs средневзвешенное месяцев, п.п.", df_x, "Откл., п.п."),
                                 ("Σ значений месяцев vs значение периода", df_s, "Разница")):
                if d.empty or tag not in set(d["Презентация"]):
                    continue
                a_ = d[d["Презентация"] == tag][col].abs()
                stat.append({"Презентация": tag, "Проверка": name, "Сравнений": len(a_),
                             "Среднее |откл.|": round(a_.mean(), 3), "Максимум |откл.|": round(a_.max(), 3),
                             "Доля ≤0,5 п.п., %": round((a_ <= 0.5).mean() * 100, 2) if "п.п." in name else None})
            sm = g["Сумма долей, %"]
            stat.append({"Презентация": tag, "Проверка": "Сумма долей в столбце, % (мин / макс)",
                         "Сравнений": len(sm), "Среднее |откл.|": None,
                         "Максимум |откл.|": f"{sm.min():.1f} / {sm.max():.1f}", "Доля ≤0,5 п.п., %": None})
        if csv_prefix:
            df_l.to_csv(f"{csv_prefix}_long.csv", index=False, sep=csv_sep, decimal=csv_decimal, encoding="utf-8-sig")
        df_l.to_excel(xw, sheet_name="Длинный формат", index=False)
        pd.DataFrame(stat).to_excel(xw, sheet_name="Точность", index=False)
        for ws in xw.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                width = max(len(str(c.value)) if c.value is not None else 0 for c in col[:200])
                ws.column_dimensions[col[0].column_letter].width = min(max(10, width + 2), 45)
    return df_w, df_l, df_c, df_x


def _worker(args):
    slide_no, path, tag, templates, read_labels = args
    global READ_LABELS
    READ_LABELS = read_labels
    ext = path.rsplit(".", 1)[-1].lower()
    if ext in ("emf", "wmf"):
        return slide_no, "вектор (EMF)", digitize_emf(path)
    if ext in ("png", "jpg", "jpeg", "bmp"):
        return slide_no, "пиксели (PNG)", digitize_png(path, templates=templates)
    return slide_no, None, None


def process_presentation(pptx_path, work_dir, tag, progress=None, use_processes=True):
    """progress(done, total, stage) - необязательный обратный вызов для индикатора прогресса."""
    from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
    imgs = extract_images_from_pptx(pptx_path, os.path.join(work_dir, "extracted_" + tag))
    raster = [p for _, p in imgs if p.rsplit(".", 1)[-1].lower() in ("png", "jpg", "jpeg", "bmp")]
    if progress:
        progress(0, len(imgs), "подготовка эталонов цифр" if not os.path.exists(TEMPLATE_CACHE) and raster
                 else "запуск распознавания")
    templates = load_digit_templates(raster) if raster else None
    import time
    t0 = time.time()
    # процессы быстрее; потоки безопаснее внутри Streamlit/Jupyter-серверов
    pool = ProcessPoolExecutor() if use_processes else ThreadPoolExecutor(max_workers=os.cpu_count() or 2)
    with pool as ex:
        results = []
        for i, r in enumerate(ex.map(_worker, [(n, p, tag, templates, READ_LABELS) for n, p in imgs]), 1):
            results.append(r)
            if progress:
                progress(i, len(imgs), "распознавание слайдов")
            if i % 20 == 0 or i == len(imgs):
                print(f"[{tag}] обработано слайдов: {i}/{len(imgs)}  ({time.time() - t0:.0f} c)", flush=True)
    wide, long_, checks = [], [], []
    for slide_no, mode, res in sorted(results, key=lambda r: r[0]):
        if not res or not res["bars"]:
            print(f"[{tag}] слайд {slide_no}: столбцы не найдены")
            continue
        bars = res["bars"]
        meta = " | ".join(res["meta"])
        if mode.startswith("пикс"):
            m_i = p_i = 0
            for b in bars:
                if b["kind"] == "Месяц":
                    b["label"] = MONTHS_PNG[m_i] if m_i < len(MONTHS_PNG) else f"M{m_i+1}"
                    m_i += 1
                else:
                    b["label"] = PERIODS_PNG[p_i] if p_i < len(PERIODS_PNG) else f"P{p_i+1}"
                    p_i += 1
        for bi, b in enumerate(bars, 1):
            row = {"Презентация": tag, "Слайд": slide_no, "Заголовок": meta, "Тип столбца": b["kind"],
                   "№ столбца": bi, "Период": b.get("label", ""), "Метод": mode,
                   "Значение под столбцом": b.get("abs"), "Рост к ПГ, %": b.get("growth")}
            tot = 0.0
            for s in b["segs"]:
                v, src = snap(s)
                row[s["name"]] = round(v, 1)
                tot += v
                long_.append({"Презентация": tag, "Слайд": slide_no, "Тип столбца": b["kind"],
                              "Период": b.get("label", ""), "Канал": s["name"],
                              "Доля, %": round(v, 1), "Измерено по границам, %": round(s["pct_geom"], 2),
                              "Напечатано на слайде, %": s.get("pct_label"), "Источник": src})
                if s.get("pct_label") is not None:
                    checks.append({"Презентация": tag, "Слайд": slide_no, "Период": b.get("label", ""),
                                   "Канал": s["name"], "Измерено, %": s["pct_geom"],
                                   "Напечатано, %": s["pct_label"],
                                   "Откл., п.п.": s["pct_geom"] - s["pct_label"]})
            row["Сумма долей, %"] = round(tot, 1)
            row["Цифры под столбцом надёжны"] = bool(b.get("abs_ok", True) and b.get("growth_ok", True))
            wide.append(row)
    return wide, long_, checks


def analyze_presentation(pptx_path, work_dir="work", tag=None, progress=None, use_processes=True,
                         read_labels=None):
    """Полный разбор одной презентации -> словарь таблиц (для приложения Streamlit и скриптов)."""
    global READ_LABELS
    if read_labels is not None:
        READ_LABELS = read_labels
    tag = tag or os.path.splitext(os.path.basename(pptx_path))[0][:25]
    w, l, c = process_presentation(pptx_path, work_dir, tag, progress, use_processes)
    return {"wide": pd.DataFrame(w), "long": pd.DataFrame(l), "checks": pd.DataFrame(c),
            "cross": pd.DataFrame(aggregate_crosscheck(w, tag)), "sums": pd.DataFrame(abs_sum_check(w, tag))}


def show_results(df_w, df_c=None, df_x=None):
    """Выводит все результаты (без обрезки строк/столбцов): в ноутбуке - таблицами, иначе текстом."""
    try:
        from IPython.display import display
    except ImportError:
        display = print
    with pd.option_context("display.max_rows", None, "display.max_columns", None,
                           "display.width", 250, "display.max_colwidth", None):
        for tag, g in df_w.groupby("Презентация", sort=False):
            print("=" * 100, f"\n{tag}: {len(g)} столбцов\n")
            display(g.dropna(axis=1, how="all"))
        for name, d in (("Измерение vs напечатанные подписи, п.п.", df_c),
                        ("Период vs средневзвешенное месяцев, п.п.", df_x)):
            if d is not None and len(d):
                print("\n" + name)
                display(d["Откл., п.п."].abs().describe())


def main(pptx_files, out_path="analysis_results.xlsx", work_dir="work", show=False, csv=True, read_labels=True):
    global READ_LABELS
    READ_LABELS = read_labels
    if not pptx_files:
        raise ValueError("Не заданы презентации. Пример: main({'Каналы': 'файл.pptx'}, 'result.xlsx')")
    missing = [p for p in pptx_files.values() if not os.path.exists(p)]
    for p in missing:
        print(f"ПРОПУЩЕН (файл не найден в {os.getcwd()}): {p}")
    pptx_files = {t: p for t, p in pptx_files.items() if os.path.exists(p)}
    if not pptx_files:
        raise FileNotFoundError("Ни одного .pptx не найдено. Загрузите презентации в папку ноутбука (панель «Файлы»).")
    os.makedirs(work_dir, exist_ok=True)
    wide, long_, checks, cross, sums = [], [], [], [], []
    for tag, path in pptx_files.items():
        w, l, c = process_presentation(path, work_dir, tag)
        wide += w
        long_ += l
        checks += c
        cross += aggregate_crosscheck(w, tag)
        sums += abs_sum_check(w, tag)
    prefix = os.path.splitext(out_path)[0] if csv else None
    res = build_excel(wide, long_, checks, cross, sums, out_path, csv_prefix=prefix)
    if csv:
        print("CSV сохранены:", ", ".join(sorted(f for f in os.listdir(os.path.dirname(prefix) or ".")
                                                 if f.startswith(os.path.basename(prefix) + "_") and f.endswith(".csv"))))
    if show:
        show_results(res[0], res[2], res[3])
    return res


def _is_notebook():
    try:
        return "ipykernel" in sys.modules and get_ipython() is not None  # noqa: F821
    except NameError:
        return False


if __name__ == "__main__" and not _is_notebook():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    args = sys.argv[1:]
    out = args.pop() if args[-1].endswith(".xlsx") else "analysis_results.xlsx"
    files = {os.path.splitext(os.path.basename(p))[0][:25]: p for p in args if p.endswith(".pptx")}
    main(files, out)
    print("Готово:", out)


def find_pptx(folder="."):
    """Все .pptx в папке -> {короткое имя: путь}."""
    import glob
    return {os.path.splitext(os.path.basename(f))[0][:25]: f for f in sorted(glob.glob(os.path.join(folder, "*.pptx")))}


# ----- Запуск в Colab/Jupyter: берёт все .pptx из текущей папки ------------------------
if _is_notebook():
    files = find_pptx()
    print("Найдены презентации:", list(files.values()))
    df_w, df_l, df_c, df_x = main(files, "analysis_results.xlsx")
