"""HTML-блоки и стили паспорта. Все данные из Steam экранируются"""

from datetime import datetime, timezone
from html import escape, unescape
from urllib.parse import urlparse

def safe_url(value):
    return escape(value) if value and urlparse(value).scheme in ("http", "https") else ""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500;700&family=PT+Mono&family=Unbounded:wght@600;800&display=swap');
.stApp { background: radial-gradient(1100px 520px at 50% -120px, #3B1D73 0%, #170C2B 70%) fixed; }
.gp, .gp * { box-sizing: border-box; }
.gp { font-family: 'Golos Text', sans-serif; color: #EFE8FF; }
.gp a { color: #C9AEFF; }
.gp-title { font-family: 'Unbounded', sans-serif; font-weight: 800; font-size: clamp(1.6rem, 5vw, 2.7rem); line-height: 1.15; margin: 0 0 6px; }
.gp-lead { color: #BBA8E3; margin: 0; }

.gp-pass { border-radius: 22px; overflow: hidden; border: 1px solid #8B63D9; background: linear-gradient(135deg, #46248A 0%, #2D1760 55%, #3A1A66 100%); box-shadow: 0 18px 50px #0A0416AA; }
.gp-pass-body { display: flex; gap: 28px; padding: 26px; flex-wrap: wrap; background: repeating-radial-gradient(circle at 92% 0%, transparent 0 17px, #FFFFFF0B 17px 18px); }
.gp-photo { width: 168px; height: 168px; border-radius: 12px; border: 3px solid #D9C6FF; object-fit: cover; }
.gp-id { flex: 1; min-width: 240px; }
.gp-name { font-family: 'Unbounded', sans-serif; font-weight: 600; font-size: 1.65rem; overflow-wrap: anywhere; }
.gp-state { margin: 4px 0 18px; color: #D9C6FF; }
.gp-fields { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 14px 18px; }
.gp-label { font-size: .8rem; color: #BBA8E3; }
.gp-value { font-size: 1.08rem; font-weight: 500; }
.gp-xp { margin-top: 18px; }
.gp-track { height: 10px; border-radius: 6px; background: #1A0D38; overflow: hidden; margin: 6px 0; }
.gp-fill { height: 100%; background: linear-gradient(90deg, #8B4DFF, #E58BFF); border-radius: 6px; }
.gp-mrz { font-family: 'PT Mono', monospace; background: #E9DEFF; color: #2A1458; padding: 12px 26px; font-size: clamp(.62rem, 2.35vw, 1.05rem); letter-spacing: .12em; line-height: 1.6; white-space: pre; overflow: hidden; }

.gp-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 6px 0; }
.gp-tile { background: #2A1752; border-radius: 14px; padding: 14px 16px; border-bottom: 3px solid #8B4DFF; }
.gp-num { font-family: 'Unbounded', sans-serif; font-weight: 600; font-size: 1.45rem; }
.gp-sub { font-size: .82rem; color: #BBA8E3; }

.gp-game { display: flex; gap: 22px; flex-wrap: wrap; align-items: flex-start; }
.gp-cover { width: min(100%, 400px); border-radius: 14px; }
.gp-game-text { flex: 1; min-width: 240px; }
.gp-h { font-family: 'Unbounded', sans-serif; font-weight: 600; font-size: 1.25rem; margin: 0 0 8px; }
.gp-chip { display: inline-block; background: #442483; border-radius: 99px; padding: 3px 12px; margin: 0 6px 6px 0; font-size: .85rem; }
.gp-achs { display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 12px; }
.gp-ach { display: flex; gap: 12px; background: #2A1752; border-radius: 14px; padding: 12px; }
.gp-ach:first-child { background: linear-gradient(135deg, #5B2BA8, #7A2F9E); outline: 1px solid #E58BFF; }
.gp-ach img { width: 56px; height: 56px; border-radius: 8px; }

.gp-bans { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
.gp-ok { border-bottom-color: #4FD6A0; }
.gp-bad { border-bottom-color: #FF6B7D; }
.gp-summary { white-space: pre-wrap; overflow-wrap: anywhere; background: #1A0D38; border-radius: 12px; padding: 14px; }
</style>
"""

COUNTRIES = {
    "RU": "Россия", "BY": "Беларусь", "UA": "Украина", "KZ": "Казахстан", "UZ": "Узбекистан",
    "KG": "Киргизия", "AM": "Армения", "GE": "Грузия", "AZ": "Азербайджан", "MD": "Молдова",
    "LV": "Латвия", "LT": "Литва", "EE": "Эстония", "PL": "Польша", "DE": "Германия",
    "FR": "Франция", "GB": "Великобритания", "US": "США", "CA": "Канада", "BR": "Бразилия",
    "CN": "Китай", "JP": "Япония", "KR": "Южная Корея", "TR": "Турция", "IS": "Исландия",
    "FI": "Финляндия", "SE": "Швеция", "NO": "Норвегия", "ES": "Испания", "IT": "Италия",
}
STATES = ["Не в сети", "В сети", "Не беспокоить", "Нет на месте", "Спит", "Хочет обменяться", "Хочет играть"]
TRANSLIT = dict(
    zip(
        "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ",
        [
            "A", "B", "V", "G", "D", "E", "E", "ZH", "Z", "I", "I", "K", "L", "M",
             "N", "O", "P", "R", "S", "T", "U", "F", "KH", "TS", "CH", "SH", "SHCH",
             "", "Y", "", "E", "IU", "IA"
        ]
    )
)


def num(x):
    """12345.6 -> '12 345,6'; None -> '—'."""
    if x is None:
        return "—"
    if isinstance(x, float) and not x.is_integer():
        s = f"{x:,.1f}"
    else:
        s = f"{int(x):,}"
    return s.replace(",", " ").replace(".", ",")


def date(value):
    return datetime.fromisoformat(value).strftime("%d.%m.%Y") if value else "—"


def age(value):
    if not value:
        return ""
    years = (datetime.now(timezone.utc) - datetime.fromisoformat(value)).days // 365
    if years < 1:
        return "меньше года"
    if years % 10 == 1 and years % 100 != 11:
        word = "год"
    elif years % 10 in (2, 3, 4) and years % 100 not in (12, 13, 14):
        word = "года"
    else:
        word = "лет"
    return f"{years} {word}"


def mrz(data):
    """Две машиночитаемые строки, как внизу настоящего паспорта"""
    p = data["profile"]
    name = "".join(TRANSLIT.get(c, c) for c in (p["personaname"] or "").upper())
    name = "".join(c if c.isascii() and c.isalnum() else "<" for c in name).strip("<")
    created = (p["account_created"] or "")[2:10].replace("-", "")
    level = (data.get("badges") or {}).get("level")
    first = f"P<STEAM<<{name or 'PLAYER'}"
    second = f"{data['steamid']}<{p['country'] or ''}<{created}<LVL{'' if level is None else level}"
    return "\n".join(line[:40].ljust(40, "<") for line in (first, second))


def field(label, value):
    return (f'<div><div class="gp-label">{escape(label)}</div>'
            f'<div class="gp-value">{escape(str(value))}</div></div>')


def passport(data, summary=None):
    p = data["profile"]
    b = data.get("badges") or {}
    country = p["country"]
    state = f"Играет: {p['playing']}" if p["playing"] else \
        STATES[p["state"] if 0 <= p["state"] < len(STATES) else 0]
    created = date(p["account_created"])
    if p["account_created"]:
        created += f" ({age(p['account_created'])})"
    fields = "".join([
        field("Страна", COUNTRIES.get(country, country) if country else "Не указана"),
        field("Аккаунт создан", created),
        field("Последний выход", date(p["last_logoff"])),
        field("Уровень Steam", num(b.get("level"))),
        field("Значков", num(b.get("count"))),
        field("SteamID64", data["steamid"]),
    ])
    xp = ""
    if b.get("status") == "ok" and b.get("xp") is not None:
        gained = b["xp"] - (b.get("xp_level_start") or 0)
        span = gained + (b.get("xp_to_next") or 0)
        share = max(0, min(100, 100 * gained / span)) if span > 0 else 0
        xp = (f'<div class="gp-xp"><span class="gp-value">{num(b["xp"])} XP</span>'
              f'<div class="gp-track"><div class="gp-fill" style="width:{share:.0f}%"></div></div>'
              f'<div class="gp-sub">До следующего уровня: {num(b.get("xp_to_next"))} XP</div></div>')
    summary_html = f'<div class="gp-xp gp-summary"><div class="gp-label">Описание игрока · LLM</div><div>{escape(summary or "Описание ещё не сгенерировано.")}</div></div>'
    return (
        '<div class="gp gp-pass"><div class="gp-pass-body">'
        f'<img class="gp-photo" src="{safe_url(p["avatarfull"])}" alt="Аватар">'
        f'<div class="gp-id"><div class="gp-name">{escape(p["personaname"] or "Без имени")}</div>'
        f'<div class="gp-state">{escape(state)}. '
        f'<a href="{safe_url(p["profileurl"])}" target="_blank">Открыть в Steam</a></div>'
        f'<div class="gp-fields">{fields}</div>{xp}{summary_html}</div></div>'
        f'<div class="gp-mrz">{escape(mrz(data))}</div></div>'
    )


def tile(value, label, sub="", cls=""):
    return (f'<div class="gp-tile {cls}"><div class="gp-label">{escape(label)}</div>'
            f'<div class="gp-num">{escape(str(value))}</div>'
            f'<div class="gp-sub">{escape(sub)}</div></div>')


def tiles(data):
    lib, rec = data["library"], data["recent"]
    total = lib.get("total_hours")
    never = lib.get("never_played_pct")
    return '<div class="gp gp-tiles">' + "".join([
        tile(num(lib.get("game_count")), "Игр в библиотеке"),
        tile(num(total), "Часов в играх",
             f"это {num(round(total / 24, 1))} суток" if total else ""),
        tile(num(rec.get("hours_2w")), "Часов за 2 недели",
             f"игр запускалось: {rec['count']}" if "count" in rec else ""),
        tile(num(lib.get("never_played")), "Ни разу не запущено",
             f"{num(never)}% библиотеки" if never is not None else ""),
    ]) + "</div>"


def game(top):
    s = top.get("store") or {}
    cover = s.get("header_image") or \
        f"https://cdn.cloudflare.steamstatic.com/steam/apps/{top['appid']}/header.jpg"
    chips = "".join(f'<span class="gp-chip">{escape(g)}</span>' for g in s.get("genres", []))
    facts = [("Наиграно часов", num(top["hours"])),
             ("Разработчик", ", ".join(s.get("developers", [])) or "—"),
             ("Издатель", ", ".join(s.get("publishers", [])) or "—"),
             ("Дата выхода", s.get("release_date") or "—"),
             ("Metacritic", s.get("metacritic") or "—")]
    if s.get("is_free") is not None:
        facts.append(("Модель", "Бесплатная" if s["is_free"] else "Платная"))
    if top.get("last_played"):
        facts.append(("Последний запуск", date(top["last_played"])))
    cats = ", ".join(s.get("categories", []))
    return (
        '<div class="gp gp-game">'
        f'<img class="gp-cover" src="{safe_url(cover)}" alt="Обложка игры">'
        f'<div class="gp-game-text"><div class="gp-h">{escape(top["name"])}</div>{chips}'
        # описание из магазина приходит с HTML-сущностями, поэтому сначала раскодируем
        f'<p>{escape(unescape(s.get("description") or ""))}</p>'
        f'<div class="gp-fields">{"".join(field(k, v) for k, v in facts)}</div>'
        f'<p class="gp-sub">{escape(cats)}</p></div></div>'
    )


def achievements(items):
    cards = []
    for a in items:
        icon = f'<img src="{safe_url(a["icon"])}" alt="">' if a.get("icon") else ""
        share = a.get("global_percent")
        rarity = f"Есть у {num(round(float(share), 1))}% игроков" if share is not None else ""
        got = f", получено {date(a['unlocktime'])}" if a.get("unlocktime") else ""
        cards.append(
            f'<div class="gp-ach">{icon}<div><div class="gp-value">{escape(a["name"])}</div>'
            f'<div class="gp-sub">{escape(a.get("description") or "")}</div>'
            f'<div class="gp-sub">{escape(rarity + got)}</div></div></div>'
        )
    return f'<div class="gp gp-achs">{"".join(cards)}</div>'


def bans(b):
    def card(label, count, text_bad, text_ok="Нет"):
        return tile(text_bad if count else text_ok, label,
                    "⚠ есть блокировка" if count else "✓ чисто",
                    "gp-bad" if count else "gp-ok")

    economy = b.get("economy_ban")
    economy_bad = economy not in (None, "none")
    cards = [
        card("VAC-баны", b["vac_bans"], num(b["vac_bans"])),
        card("Игровые баны", b["game_bans"], num(b["game_bans"])),
        card("Бан сообщества", b["community_banned"], "Есть"),
        card("Торговая блокировка", economy_bad, str(economy)),
    ]
    note = ""
    if b["vac_bans"] or b["game_bans"]:
        note = f'<p>Дней с последнего бана: {num(b["days_since_last_ban"])}</p>'
    return f'<div class="gp gp-bans">{"".join(cards)}</div><div class="gp">{note}</div>'
