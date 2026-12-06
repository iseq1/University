"""Вкладки паспорта и графики Steam."""
import altair as alt
import pandas as pd
import streamlit as st
from . import passport as ui
from .stats_ru import translate
from src.frontend.utils import call, client

def notice(section, what):
    """Сообщение вместо раздела, который не удалось показать. True, если раздел доступен."""
    if section["status"] == "ok":
        return True
    if section["status"] == "hidden":
        st.info(f"{what}: скрыто настройками приватности.")
    else:
        st.warning(f"{what}: не удалось загрузить. Нажмите «Обновить данные».")
    return False


def bar_chart(games, column, title):
    df = pd.DataFrame(games)[["appid", "name", column]]
    # у двух разных игр может быть одинаковое название
    df.loc[df["name"].duplicated(keep=False), "name"] += " (" + df["appid"].astype(str) + ")"
    y = alt.Y("name:N", sort=None, title=None, axis=alt.Axis(labelLimit=240))
    base = alt.Chart(df).encode(
        y=y,
        x=alt.X(f"{column}:Q", title="Часы", scale=alt.Scale(domainMin=0, nice=True)),
        tooltip=[alt.Tooltip("name:N", title="Игра"),
                 alt.Tooltip(f"{column}:Q", title="Часы", format=",.1f")],
    )
    bars = base.mark_bar(color="#9B6BFF", cornerRadiusEnd=4, size=18)
    labels = base.mark_text(align="left", dx=6, color="#EFE8FF").encode(
        text=alt.Text(f"{column}:Q", format=",.1f"))
    chart = (
        (bars + labels)
        .properties(title=title, height=max(110, 32 * len(df)), padding={"right": 45,
                    "left": 5, "top": 5, "bottom": 5})
        .configure(background="transparent")
        .configure_view(strokeWidth=0, clip=False)
        .configure_axis(gridColor="#3D2870", domainColor="#5A3F9A",
                        labelColor="#D9C6FF", titleColor="#BBA8E3")
        .configure_title(color="#EFE8FF", anchor="start")
    )
    st.altair_chart(chart, use_container_width=True, theme=None)


def show_top_game(top, library):
    if top is None:
        if notice(library, "Игры"):
            st.info("Ни в одной игре пока нет наигранных часов.")
        return
    st.html(ui.game(top))

    ach = top["achievements"]
    st.subheader("Достижения")
    if ach["status"] == "none":
        st.info("В этой игре нет достижений.")
    elif notice(ach, "Достижения"):
        st.progress(ach["unlocked"] / ach["total"],
                    text=f"Открыто {ach['unlocked']} из {ach['total']} "
                         f"({ui.num(ach['unlocked_pct'])}%)")
        if ach["list"]:
            st.caption("Сначала самые редкие. Выделено самое редкое.")
            st.html(ui.achievements(ach["list"][:9]))
            if len(ach["list"]) > 9:
                with st.expander(f"Все открытые достижения ({len(ach['list'])})"):
                    st.html(ui.achievements(ach["list"]))

    st.subheader("Статистика в игре")
    st.info("Игра не отдаёт статистику по этому игроку.")


REGIONS = {"Россия": "ru", "Казахстан": "kz", "Беларусь": "by", "Украина": "ua",
           "Германия": "de", "Великобритания": "gb", "США": "us"}
MAX_PRICED = 4000  # столько игр backend принимает за один запрос цен


def money(value, currency):
    text = f"{value:,.0f}" if round(value, 2).is_integer() else f"{value:,.2f}"
    text = text.replace(",", "\u00a0").replace(".", ",")
    return f"{text} {currency}"


def library_prices(games):
    """Стоимость библиотеки по сегодняшним ценам магазина. Возвращает (appid -> цена, валюта) или None."""
    if not st.toggle("Показать стоимость игр", key="show_prices"):
        return None
    if len(games) > MAX_PRICED:
        st.info(f"В библиотеке больше {MAX_PRICED} игр, стоимость не считается.")
        return None
    region = st.selectbox("Цены для региона", list(REGIONS), key="price_region")
    appids = sorted({g["appid"] for g in games})
    cache = st.session_state.setdefault("price_cache", {})
    key = (REGIONS[region], tuple(appids))
    result = cache.get(key)
    if result is None:
        with st.spinner("Узнаём цены в магазине…"):
            result = call(client().post, "/api/v1/steam/prices",
                          json={"app_ids": appids, "country": REGIONS[region]})
        if result is None:  # call уже показал ошибку
            return None
        cache[key] = result
    prices = {int(app_id): p for app_id, p in result["prices"].items()}
    if not prices:
        st.info("Для этого региона магазин не отдал ни одной цены.")
        return None
    currency = result["currency"]
    total = sum(p["final"] for p in prices.values())
    full = sum(p["initial"] for p in prices.values())
    unplayed = sum(prices[g["appid"]]["final"] for g in games
                   if not g["minutes"] and g["appid"] in prices)
    first, second, third = st.columns(3)
    first.metric("Библиотека сейчас стоит", money(total, currency))
    second.metric("Без скидок", money(full, currency))
    third.metric("Ни разу не запущено на", money(unplayed, currency))
    st.caption(f"Цена известна для {len(prices)} игр из {len(appids)}. Остальные бесплатные, "
               "сняты с продажи или не продаются в этом регионе, в сумму они не входят. "
               "Это сегодняшние цены магазина, а не потраченные на игры деньги.")
    return {app_id: p["final"] for app_id, p in prices.items()}, currency


def show_library(lib):
    if not notice(lib, "Библиотека игр"):
        return
    if not lib["games"]:
        st.info("Библиотека пуста.")
        return
    played = [g for g in lib["games"] if g["minutes"]]
    if played:
        bar_chart(played[:10], "hours", "Больше всего наиграно")
    priced = library_prices(lib["games"])
    st.subheader("Все игры")
    only_new = st.toggle("Только ни разу не запущенные")
    rows = [g for g in lib["games"] if not only_new or not g["minutes"]]
    df = pd.DataFrame(rows, columns=["icon", "name", "hours", "last_played", "appid"])
    df["last_played"] = pd.to_datetime(df["last_played"], utc=True)
    df["appid"] = "https://store.steampowered.com/app/" + df["appid"].astype(str)
    columns = {
        "icon": st.column_config.ImageColumn(""),
        "name": "Игра",
        "hours": st.column_config.NumberColumn("Часы", format="%.1f"),
        "last_played": st.column_config.DateColumn("Последний запуск", format="DD.MM.YYYY"),
        "appid": st.column_config.LinkColumn("Магазин", display_text="Открыть"),
    }
    if priced:
        prices, currency = priced
        # appid в df уже превращён в ссылку, поэтому цены берём по rows
        df.insert(3, "price", pd.to_numeric([prices.get(g["appid"]) for g in rows]))
        columns["price"] = st.column_config.NumberColumn(f"Цена, {currency}", format="%.2f")
    if df["last_played"].isna().all():  # Steam часто не отдаёт эту дату для чужих профилей
        df = df.drop(columns="last_played")
    st.dataframe(df, hide_index=True, use_container_width=True, height=480, column_config=columns)


def show_recent(rec):
    if not notice(rec, "Недавние игры"):
        return
    if not rec["games"]:
        st.info("За последние 2 недели игр не запускалось.")
        return
    games = sorted(rec["games"], key=lambda g: g["hours_2w"], reverse=True)
    bar_chart(games, "hours_2w", "Часы за последние 2 недели")


def show_bans(bans):
    if notice(bans, "Баны"):
        st.html(ui.bans(bans))


