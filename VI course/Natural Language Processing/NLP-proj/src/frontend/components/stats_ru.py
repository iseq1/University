"""Русские названия статистики Counter-Strike 2. Работает без интернета.

Названия игр, карт и оружия остаются английскими.
Чего нет в словаре, показывается так, как прислал Steam.
"""
import re

# Внутренние коды оружия -> обычные названия
WEAPONS = {
    "deagle": "Desert Eagle", "glock": "Glock-18", "elite": "Dual Berettas",
    "fiveseven": "Five-SeveN", "awp": "AWP", "ak47": "AK-47", "aug": "AUG", "famas": "FAMAS",
    "g3sg1": "G3SG1", "p90": "P90", "mac10": "MAC-10", "ump45": "UMP-45",
    "xm1014": "XM1014", "m249": "M249", "hkp2000": "P2000", "p250": "P250",
    "sg556": "SG 553", "scar20": "SCAR-20", "ssg08": "SSG 08", "mp7": "MP7", "mp9": "MP9",
    "nova": "Nova", "negev": "Negev", "sawedoff": "Sawed-Off", "bizon": "PP-Bizon",
    "tec9": "Tec-9", "mag7": "MAG-7", "m4a4": "M4A4", "galil ar": "Galil AR",
    "molotov": "коктейль Молотова", "taser": "Zeus (электрошокер)",
}

MAPS = {
    "cs_office": "Office", "de_cbble": "Cobblestone", "de_dust2": "Dust II",
    "de_inferno": "Inferno", "de_nuke": "Nuke", "de_train": "Train", "de_bank": "Bank",
    "de_vertigo": "Vertigo", "bank": "Bank", "train": "Train", "vertigo": "Vertigo",
    "lake": "Lake", "safehouse": "Safehouse", "sugarcane": "Sugarcane",
    "stmarc": "St. Marc", "shoots": "Shoots", "baggage": "Baggage",
}

EXACT = {
    "Enemy players killed": "Убито противников",
    "Player Deaths": "Смерти",
    "Time Played": "Время в игре (в секундах)",
    "Bombs Planted": "Установлено бомб",
    "Bombs Defused": "Обезврежено бомб",
    "Rounds Won": "Выиграно раундов",
    "Damage Done to Enemies": "Урон по противникам",
    "Money Earned": "Заработано денег",
    "Hostages Rescued": "Спасено заложников",
    "Knife Kills": "Убийства ножом",
    "HE Grenade Kills": "Убийства осколочной гранатой",
    "Headshots": "Убийства в голову",
    "Kills with enemy weapons": "Убийства оружием противника",
    "Pistol Rounds Won": "Выиграно пистолетных раундов",
    "Weapons Donated": "Подарено оружия союзникам",
    "Blind Ememies Killed": "Убито ослеплённых противников",  # опечатка есть в самом Steam
    "Knife Fights Won": "Выиграно ножевых дуэлей",
    "Zoomed Snipers Killed": "Убито снайперов, смотревших в прицел",
    "Dominations": "Доминирования",
    "Domination Overkills": "Добивания при доминировании",
    "Revenges": "Отомщения",
    "Shots Hit": "Попадания",
    "Shots Fired": "Выстрелы",
    "Rounds Played": "Сыграно раундов",
    "Demolition bombs placed": "Режим «Уничтожение объекта»: установлено бомб",
    "Demolition bombs defused": "Режим «Уничтожение объекта»: обезврежено бомб",
    "Demolition matches won": "Выиграно матчей «Уничтожение объекта»",
    "Arms Race matches won": "Выиграно матчей «Гонка вооружений»",
    "total rounds of Arsenal Mode won": "Режим «Арсенал»: выиграно раундов",
    "total rounds of Arsenal Mode played": "Режим «Арсенал»: сыграно раундов",
    "Arsenal Mode matches played": "Режим «Арсенал»: сыграно матчей",
    "Arsenal Mode contribution score": "Режим «Арсенал»: очки вклада",
    "contribution score": "Очки вклада",
    "total_matches_won": "Выиграно матчей",
    "total matches played": "Сыграно матчей",
    "total_gg_matches_won": "Выиграно матчей в режиме Gun Game",
    "total_mvps": "Сколько раз лучший игрок раунда (MVP)",
    "Matches with Earned XP": "Матчи с полученным опытом",
    "Official Competitive Wins": "Победы в официальных соревновательных матчах",
}

LAST_MATCH = {
    "t_wins": "раундов выиграли террористы",
    "ct_wins": "раундов выиграл спецназ",
    "wins": "выиграно раундов",
    "max_players": "максимум игроков",
    "kills": "убийства",
    "deaths": "смерти",
    "mvps": "лучший игрок раунда (MVP)",
    "favweapon_id": "номер любимого оружия",
    "favweapon_shots": "выстрелы из любимого оружия",
    "favweapon_hits": "попадания из любимого оружия",
    "favweapon_kills": "убийства любимым оружием",
    "damage": "нанесённый урон",
    "money_spent": "потрачено денег",
    "dominations": "доминирования",
    "revenges": "отомщения",
    "contribution_score": "очки вклада",
    "gg_contribution_score": "очки вклада в режиме Gun Game",
    "rounds": "раундов",
}

# Подсказки обучения (GI.lesson.*)
LESSONS = {
    "csgo_instr_explain_buymenu": "меню покупки",
    "csgo_instr_explain_buyarmor": "покупка брони",
    "csgo_instr_explain_plant_bomb": "установка бомбы",
    "csgo_instr_explain_bomb_carrier": "игрок с бомбой",
    "bomb_sites_a": "точка закладки A",
    "bomb_sites_b": "точка закладки B",
    "csgo_instr_explain_follow_bomber": "следовать за игроком с бомбой",
    "csgo_instr_explain_pickup_bomb": "подобрать бомбу",
    "csgo_instr_explain_prevent_bomb_pickup": "не дать подобрать бомбу",
    "csgo_cycle_weapons_kb": "переключение оружия",
    "csgo_instr_explain_zoom": "прицеливание",
    "csgo_instr_explain_reload": "перезарядка",
    "tr_explain_plant_bomb": "установка бомбы (тренировка)",
    "version_number": "номер версии",
    "csgo_hostage_lead_to_hrz": "отвести заложника в зону спасения",
    "csgo_instr_rescue_zone": "зона спасения",
    "csgo_instr_explain_inspect": "осмотр оружия",
}

KINDS = {"kills": "Убийства", "shots": "Выстрелы", "shot": "Выстрелы", "hits": "Попадания"}

MAP_PATTERNS = [
    (r"total_wins_map_(\w+)", "Выиграно раундов на карте {}"),
    (r"total_rounds_map_(\w+)", "Сыграно раундов на карте {}"),
    (r"total rounds won (?:in|on) (\w+)", "Всего выиграно раундов на карте {}"),
    (r"rounds played on map (\w+)", "Всего сыграно раундов на карте {}"),
    (r"wins on map (\w+)", "Победы на карте {}"),
    (r"(?:total )?matches won on (?:map )?(\w+)", "Выиграно матчей на карте {}"),
]


def translate(name):
    if name in EXACT:
        return EXACT[name]

    low = name.lower()
    if low.startswith("gi.lesson."):
        lesson = LESSONS.get(low[len("gi.lesson."):])
        return f"Подсказка обучения: {lesson}" if lesson else name

    if low.startswith("last_match_"):
        what = LAST_MATCH.get(low[len("last_match_"):])
        return f"Последний матч: {what}" if what else name

    # total_kills_ak47, total shots galil AR
    m = re.fullmatch(r"total[_ ](kills|shots?|hits)[_ ](.+)", low)
    if m and m.group(2) in WEAPONS:
        return f"{KINDS[m.group(1)]}: {WEAPONS[m.group(2)]}"

    for pattern, text in MAP_PATTERNS:
        m = re.fullmatch(pattern, low)
        if m and m.group(1) in MAPS:
            return text.format(MAPS[m.group(1)])

    # «CV-47 Kills»: название оружия оставляем как в Steam
    if name.endswith(" Kills"):
        return f"Убийства: {name[:-len(' Kills')]}"

    return name