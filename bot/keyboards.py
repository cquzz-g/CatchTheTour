from vk_api.keyboard import VkKeyboard, VkKeyboardColor

COUNTRIES = ["Абхазия", "Осетия", "Вьетнам", "Турция", "ОАЭ", "Италия"]
SEASONS = ["Зима", "Весна", "Лето", "Осень"]
AUDIENCES = [
    "Семьи с детьми",
    "Пары и молодёжь",
    "Туры выходного дня",
    "Соло-туристы",
]
BUDGET_OPTIONS = [
    ("До 25 000 ₽", 25000),
    ("До 55 000 ₽", 55000),
    ("До 100 000 ₽", 100000),
    ("Любой бюджет", 0),
]

def main_menu_keyboard():
    """Постоянная нижняя клавиатура главного меню."""
    kb = VkKeyboard(one_time=False)
    kb.add_button("🔥 Горящие туры", color=VkKeyboardColor.POSITIVE)
    kb.add_button("🔎 Подобрать тур", color=VkKeyboardColor.PRIMARY)
    kb.add_line()
    kb.add_button("❤️ Избранное", color=VkKeyboardColor.SECONDARY)
    kb.add_button("🌤 Курс и погода", color=VkKeyboardColor.SECONDARY)
    kb.add_line()
    kb.add_button("🔄 Сбросить фильтры", color=VkKeyboardColor.NEGATIVE)
    kb.add_button("ℹ️ Помощь", color=VkKeyboardColor.PRIMARY)
    return kb.get_keyboard()

def countries_keyboard():
    """Шаг 1: inline-кнопки выбора направления."""
    kb = VkKeyboard(inline=True)
    for idx, country in enumerate(COUNTRIES):
        if idx > 0 and idx % 2 == 0:
            kb.add_line()
        kb.add_button(
            country,
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "set_country", "value": country},
        )
    kb.add_line()
    kb.add_button(
        "Любое направление",
        color=VkKeyboardColor.SECONDARY,
        payload={"action": "set_country", "value": ""},
    )
    return kb.get_keyboard()

def budgets_keyboard():
    """Шаг 2: inline-кнопки выбора максимального бюджета."""
    kb = VkKeyboard(inline=True)
    for idx, (label, amount) in enumerate(BUDGET_OPTIONS):
        if idx > 0 and idx % 2 == 0:
            kb.add_line()
        kb.add_button(
            label,
            color=VkKeyboardColor.POSITIVE,
            payload={"action": "set_budget", "value": amount},
        )
    return kb.get_keyboard()

def seasons_keyboard():
    """Шаг 3: inline-кнопки выбора сезона поездки."""
    kb = VkKeyboard(inline=True)
    for idx, season in enumerate(SEASONS):
        if idx == 2:
            kb.add_line()
        kb.add_button(
            season,
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "set_season", "value": season},
        )
    kb.add_line()
    kb.add_button(
        "Любой сезон",
        color=VkKeyboardColor.SECONDARY,
        payload={"action": "set_season", "value": ""},
    )
    return kb.get_keyboard()

def audiences_keyboard():
    """Шаг 4: inline-кнопки выбора формата отдыха (сегмента аудитории)."""
    kb = VkKeyboard(inline=True)
    for idx, aud in enumerate(AUDIENCES):
        if idx == 2:
            kb.add_line()
        kb.add_button(
            aud,
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "set_audience", "value": aud},
        )
    kb.add_line()
    kb.add_button(
        "Любой формат",
        color=VkKeyboardColor.SECONDARY,
        payload={"action": "set_audience", "value": ""},
    )
    return kb.get_keyboard()

def tour_card_keyboard(tour_id, is_favorite=False):
    """Inline-кнопки под карточкой конкретного тура."""
    kb = VkKeyboard(inline=True)
    if is_favorite:
        kb.add_button(
            "💔 Убрать из избранного",
            color=VkKeyboardColor.NEGATIVE,
            payload={"action": "fav_remove", "tour_id": tour_id},
        )
    else:
        kb.add_button(
            "❤️ В избранное",
            color=VkKeyboardColor.POSITIVE,
            payload={"action": "fav_add", "tour_id": tour_id},
        )
    kb.add_button(
        "🌤 Погода на курорте",
        color=VkKeyboardColor.PRIMARY,
        payload={"action": "weather", "tour_id": tour_id},
    )
    return kb.get_keyboard()

def results_controls_keyboard(next_offset, has_more, sort_by):
    """Inline-кнопки пагинации, сортировки и изменения параметров под подборкой."""
    kb = VkKeyboard(inline=True)
    if has_more:
        kb.add_button(
            "Показать ещё 3 тура",
            color=VkKeyboardColor.POSITIVE,
            payload={"action": "more_tours", "offset": next_offset, "sort_by": sort_by},
        )
        kb.add_line()

    if sort_by == "price":
        kb.add_button(
            "⭐ Сначала по рейтингу",
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "sort_tours", "sort_by": "rating"},
        )
    else:
        kb.add_button(
            "💰 Сначала дешевле",
            color=VkKeyboardColor.PRIMARY,
            payload={"action": "sort_tours", "sort_by": "price"},
        )

    kb.add_button(
        "Изменить параметры",
        color=VkKeyboardColor.SECONDARY,
        payload={"action": "restart_filters"},
    )
    return kb.get_keyboard()

def empty_results_keyboard():
    """Inline-кнопки помощи, если по выбранным фильтрам ничего не нашлось."""
    kb = VkKeyboard(inline=True)
    kb.add_button(
        "Увеличить бюджет",
        color=VkKeyboardColor.POSITIVE,
        payload={"action": "change_budget"},
    )
    kb.add_button(
        "Изменить параметры",
        color=VkKeyboardColor.PRIMARY,
        payload={"action": "restart_filters"},
    )
    kb.add_line()
    kb.add_button(
        "Сбросить фильтры",
        color=VkKeyboardColor.NEGATIVE,
        payload={"action": "reset_all"},
    )
    return kb.get_keyboard()
