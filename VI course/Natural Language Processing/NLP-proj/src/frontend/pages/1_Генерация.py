"""Геймерский паспорт и пакетная генерация."""
import json
import streamlit as st
from src.frontend.utils import require_login, call
from src.frontend.components import passport as ui
from src.frontend.components.sections import show_top_game, show_library, show_recent, show_bans

api = require_login()
st.html('<div class="gp"><h1 class="gp-title">Геймерский паспорт</h1><p class="gp-lead">Вставьте ссылку на профиль Steam</p></div>')
single, batch = st.tabs(["Один профиль", "Пакетная генерация"])

with single:
    with st.form("passport_search"):
        left, right = st.columns([4, 1], vertical_alignment="bottom")
        identifier = left.text_input("SteamID64 или ссылка на профиль", placeholder="https://steamcommunity.com/id/имя")
        submit = right.form_submit_button("Показать паспорт", type="primary", use_container_width=True)
        refresh = st.checkbox("Обновить данные Steam")
    if submit:
        st.session_state.pop("passport_data", None)
        st.session_state.pop("passport_generation", None)
        st.session_state.pop("last_request_id", None)
        if not identifier.strip():
            st.warning("Укажите профиль Steam")
        else:
            with st.spinner("Оформляем паспорт…"):
                data = call(api.post, "/api/v1/steam/passport", json={"profile_url": identifier.strip(), "refresh": refresh})
            if data:
                st.session_state["passport_data"] = data
    data = st.session_state.get("passport_data")
    if data:
        result = st.session_state.get("passport_generation") or {}
        st.html(ui.passport(data, result.get("summary")))
        with st.form("passport_llm"):
            mode = st.selectbox("Режим генерации", ["full", "baseline"])
            use_cache = st.checkbox("Использовать кэш LLM", value=True)
            source = st.text_area("Дополнительные сведения (необязательно)")
            generate = st.form_submit_button("Сгенерировать описание LLM", type="primary")
        if generate:
            profile = data["generation_profile"]
            payload = {"steam_id": data["steamid"], "profile": profile, "mode": mode, "use_cache": use_cache}
            if source.strip():
                payload["input_text"] = (json.dumps(profile, ensure_ascii=False) + "\nДополнительные сведения: " + source.strip())[:30000]
            with st.spinner("Генерируем описание…"):
                generated = call(api.post, "/api/v1/generate", json=payload)
            if generated:
                st.session_state["passport_generation"] = generated
                st.session_state["last_request_id"] = generated.get("request_id")
                st.rerun()
        if result:
            st.caption(f"Request ID: {result.get('request_id')} · кэш: {result.get('cached')}")
            for warning in result.get("warnings", []):
                st.warning(warning)
        if data["profile"]["visibility"] != 3:
            st.warning("Профиль закрыт: игровые данные могут быть недоступны.")
        st.html(ui.tiles(data))
        top, library, recent, bans, retrieval = st.tabs(["Главная игра", "Библиотека", "Последние 2 недели", "Баны", "Retrieval"])
        with top:
            show_top_game(data["top_game"], data["library"])
        with library:
            show_library(data["library"])
        with recent:
            show_recent(data["recent"])
        with bans:
            show_bans(data["bans"])
        with retrieval:
            sources = result.get("retrieved_sources", [])
            if sources:
                st.dataframe(sources, use_container_width=True)
            else:
                st.info("Источники появятся после полной генерации без попадания в кэш, если поиск вернул результаты.")
            with st.form("retrieval_search"):
                query = st.text_area("Поисковый запрос", value=data["profile"].get("personaname") or "")
                search = st.form_submit_button("Проверить Retrieval")
            if search and query.strip():
                found = call(api.post, "/api/v1/retrieval/search", json={"query": query.strip()})
                if found:
                    for warning in found.get("warnings", []):
                        st.warning(warning)
                    st.dataframe(found.get("sources", []), use_container_width=True)
        st.download_button("Скачать паспорт (JSON)", json.dumps({**data, "generation": result}, ensure_ascii=False, indent=2),
                           file_name=f"steam_passport_{data['steamid']}.json", mime="application/json")

with batch:
    ids = st.text_area("SteamID64 (по одному на строку, максимум 20)")
    batch_mode = st.selectbox("Режим пакета", ["baseline", "full"])
    uploaded = st.file_uploader("Или загрузите TXT с одним SteamID64 на строку", type=["txt"])

    if st.button("Запустить пакет генерации"):
        source_lines = uploaded.getvalue().decode("utf-8-sig") if uploaded else ids
        values = [x.strip() for x in source_lines.splitlines() if x.strip()]

        if not 1 <= len(values) <= 20:
            st.error("Укажите от 1 до 20 SteamID")

        else:
            result = call(
                api.post,
                "/api/v1/generate/batch",
                json={
                    "items": [
                        {
                            "profile_url": v,
                            "mode": batch_mode,
                            "use_cache": False
                        } for v in values
                    ]
                }
            )

            if result:
                st.json(result)
                st.download_button(
                    "Сохранить JSON",
                    json.dumps(result, ensure_ascii=False, indent=2),
                    "batch.json",
                    "application/json"
                )
