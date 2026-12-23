import json
import sqlalchemy as sa
from vk_api.keyboard import VkKeyboard
from vk_api.utils import get_random_id

from bot.keyboards import (
    audiences_keyboard,
    budgets_keyboard,
    countries_keyboard,
    empty_results_keyboard,
    main_menu_keyboard,
    results_controls_keyboard,
    seasons_keyboard,
    tour_card_keyboard,
)
from data import db_sessions
from data.tour import Tour
from services.external_api import (
    RESORT_COORDS,
    format_price_in_currencies,
    get_currency_rates,
    get_resort_weather,
)
from services.tour_service import (
    add_favorite,
    count_filtered_tours,
    find_tours_by_filters,
    get_avg_price_by_country,
    get_hot_tours,
    get_or_create_user,
    get_user_favorites,
    remove_favorite,
    reset_user_filters,
)

DEFAULT_KB = main_menu_keyboard()
PAGE_SIZE = 3

def send_message(vk, peer_id, text, keyboard=DEFAULT_KB):
    vk.messages.send(
        peer_id=peer_id,
        message=text,
        keyboard=keyboard,
        random_id=get_random_id(),
    )

def build_badges(tour, avg_prices):
    """Формирует честные бейджи тура строго на основе значений из базы данных."""
    badges = []
    if tour.bookings_count >= 110:
        badges.append("🔥 Популярный выбор")
    if tour.user_rating >= 4.6:
        badges.append("⭐ Высокий рейтинг")
    country_avg = avg_prices.get(tour.country)
    if country_avg and tour.total_price < country_avg:
        badges.append("💰 Выгодная цена")
    return badges

def format_tour_card(tour, rates=None, avg_prices=None):
    """Собирает наглядную текстовую карточку тура."""
    price_line = format_price_in_currencies(tour.total_price, rates)
    if rates:
        currency_note = " (по курсу ЦБ РФ)" if rates.get("is_live") else " (ориентировочный курс)"
    else:
        currency_note = ""
    badges = build_badges(tour, avg_prices or {})

    lines = [f"🌍 {tour.country} — Тур №{tour.id}"]
    if badges:
        lines.append(" | ".join(badges))

    lines.extend([
        f"💵 Стоимость: {price_line}{currency_note}",
        f"📅 Длительность и сезон: {tour.duration_days} дн. · {tour.season}",
        f"🏨 Отель и питание: {tour.hotel_stars}★ · {tour.meal_type}",
        f"👥 Формат отдыха: {tour.audience_type}",
        f"⭐ Рейтинг: {tour.user_rating} / 5.0 · Бронирований: {tour.bookings_count}",
    ])
    return "\n".join(lines)

def format_active_filters(user, sort_by="price"):
    """Возвращает краткую сводку активных параметров поиска пользователя."""
    country = user.filter_country or "любое"
    budget = f"до {user.filter_max_budget:,} ₽".replace(",", " ") if user.filter_max_budget else "любой"
    season = user.filter_season or "любой"
    audience = user.filter_audience or "любой"
    sort_label = "сначала по рейтингу" if sort_by == "rating" else "сначала дешевле"

    return (
        "📋 Ваши активные фильтры:\n"
        f"• Направление: {country}\n"
        f"• Бюджет: {budget}\n"
        f"• Сезон: {season}\n"
        f"• Формат отдыха: {audience}\n"
        f"• Сортировка: {sort_label}"
    )

def parse_payload(raw_payload):
    if not raw_payload:
        return {}
    if isinstance(raw_payload, dict):
        return raw_payload
    try:
        parsed = json.loads(raw_payload)
        return parsed if isinstance(parsed, dict) else {}
    except (json.JSONDecodeError, TypeError):
        return {}

def send_tour_cards(vk, session, peer_id, tours, favorite_ids, header):
    rates = get_currency_rates()
    avg_prices = get_avg_price_by_country(session)
    send_message(vk, peer_id, header)
    for tour in tours:
        text = format_tour_card(tour, rates=rates, avg_prices=avg_prices)
        kb = tour_card_keyboard(tour.id, is_favorite=(tour.id in favorite_ids))
        send_message(vk, peer_id, text, keyboard=kb)

def send_filtered_page(vk, session, user, peer_id, offset=0, sort_by="price"):
    """Отправляет страницу результатов подбора вместе с фильтрами и пагинацией."""
    total_found = count_filtered_tours(session, user)
    filters_summary = format_active_filters(user, sort_by=sort_by)

    if total_found == 0:
        send_message(
            vk,
            peer_id,
            f"{filters_summary}\n\n"
            "😕 По этим параметрам подходящих туров не нашлось.\n"
            "Попробуйте увеличить бюджет, поменять сезон или сбросить фильтры:",
            keyboard=empty_results_keyboard(),
        )
        return

    tours = find_tours_by_filters(session, user, offset=offset, limit=PAGE_SIZE, sort_by=sort_by)
    if not tours:
        send_message(
            vk,
            peer_id,
            "Вы просмотрели все подходящие туры по этим параметрам.",
            keyboard=results_controls_keyboard(0, has_more=False, sort_by=sort_by),
        )
        return

    fav_ids = {t.id for t in get_user_favorites(session, user.id)}
    shown_from = offset + 1
    shown_to = offset + len(tours)
    header = f"{filters_summary}\n\nНайдено туров: {total_found} (показаны {shown_from}–{shown_to}):"

    send_tour_cards(vk, session, peer_id, tours, fav_ids, header)

    has_more = shown_to < total_found
    controls_text = (
        f"Показано {shown_to} из {total_found}. Выберите дальнейшее действие:"
        if has_more
        else f"Показаны все найденные варианты ({total_found} из {total_found})."
    )
    send_message(
        vk,
        peer_id,
        controls_text,
        keyboard=results_controls_keyboard(shown_to, has_more=has_more, sort_by=sort_by),
    )

def handle_inline_action(vk, session, user, peer_id, data):
    action = data.get("action")

    if action == "set_country":
        value = data.get("value") or None
        user.filter_country = value
        user.state = "pick_budget"
        session.commit()
        chosen = value or "любое"
        send_message(
            vk,
            peer_id,
            f"Направление: {chosen}.\nШаг 2 из 4 — выберите максимальный бюджет:",
            keyboard=budgets_keyboard(),
        )
        return True

    if action == "set_budget":
        raw_val = int(data.get("value", 0))
        user.filter_max_budget = raw_val if raw_val > 0 else None
        user.state = "pick_season"
        session.commit()
        chosen = f"до {raw_val:,} ₽".replace(",", " ") if raw_val > 0 else "любой"
        send_message(
            vk,
            peer_id,
            f"Бюджет: {chosen}.\nШаг 3 из 4 — выберите сезон поездки:",
            keyboard=seasons_keyboard(),
        )
        return True

    if action == "set_season":
        value = data.get("value") or None
        user.filter_season = value
        user.state = "pick_audience"
        session.commit()
        chosen = value or "любой"
        send_message(
            vk,
            peer_id,
            f"Сезон: {chosen}.\nШаг 4 из 4 — выберите формат отдыха:",
            keyboard=audiences_keyboard(),
        )
        return True

    if action == "set_audience":
        value = data.get("value") or None
        user.filter_audience = value
        user.state = "menu"
        session.commit()
        send_filtered_page(vk, session, user, peer_id, offset=0, sort_by="price")
        return True

    if action == "more_tours":
        offset = int(data.get("offset", 0))
        sort_by = data.get("sort_by", "price")
        send_filtered_page(vk, session, user, peer_id, offset=offset, sort_by=sort_by)
        return True

    if action == "sort_tours":
        sort_by = data.get("sort_by", "price")
        send_filtered_page(vk, session, user, peer_id, offset=0, sort_by=sort_by)
        return True

    if action == "restart_filters":
        user.state = "pick_country"
        session.commit()
        send_message(
            vk,
            peer_id,
            "Шаг 1 из 4 — выберите направление:",
            keyboard=countries_keyboard(),
        )
        return True

    if action == "change_budget":
        user.filter_max_budget = None
        user.state = "menu"
        session.commit()
        send_message(vk, peer_id, "Ограничение по бюджету снято. Обновляю подборку:")
        send_filtered_page(vk, session, user, peer_id, offset=0, sort_by="price")
        return True

    if action == "reset_all":
        reset_user_filters(session, user)
        send_message(vk, peer_id, "Все фильтры сброшены. Нажмите «🔎 Подобрать тур» или «🔥 Горящие туры».")
        return True

    if action == "fav_add":
        tour_id = int(data.get("tour_id", 0))
        status, tour = add_favorite(session, user.id, tour_id)
        if status == "added":
            send_message(vk, peer_id, f"❤️ Тур №{tour.id} ({tour.country}) добавлен в избранное.")
        elif status == "exists":
            send_message(vk, peer_id, f"Тур №{tour.id} уже есть в вашем избранном.")
        else:
            send_message(vk, peer_id, "Тур не найден.")
        return True

    if action == "fav_remove":
        tour_id = int(data.get("tour_id", 0))
        if remove_favorite(session, user.id, tour_id):
            send_message(vk, peer_id, f"💔 Тур №{tour_id} удалён из избранного.")
        else:
            send_message(vk, peer_id, "Этот тур не найден в вашем избранном.")
        return True

    if action == "weather":
        tour_id = int(data.get("tour_id", 0))
        tour = session.scalar(sa.select(Tour).where(Tour.id == tour_id))
        if tour is None:
            send_message(vk, peer_id, "Тур не найден.")
            return True
        weather_text = get_resort_weather(tour.country)
        if weather_text:
            send_message(vk, peer_id, f"🌤 Погода сейчас ({tour.country}) — {weather_text}")
        else:
            send_message(vk, peer_id, "Сервис погоды временно недоступен, попробуйте чуть позже.")
        return True

    return False

def normalize_command(text):
    """Убирает ведущие эмодзи и пробелы, чтобы кнопки работали и с эмодзи, и текстом."""
    cleaned = text.strip().lower()
    for prefix in ("🔥", "🔎", "❤️", "🌤", "🔄", "ℹ️"):
        cleaned = cleaned.replace(prefix, "")
    return cleaned.strip()

def handle_message(vk, message):
    if message.get("out", 0) != 0 or message.get("from_id", 0) < 0:
        return

    from_id = message["from_id"]
    peer_id = message["peer_id"]
    text = message.get("text", "").strip()
    cmd = normalize_command(text)
    data = parse_payload(message.get("payload"))

    if peer_id != from_id:
        send_message(
            vk,
            peer_id,
            "Для сохранения личных фильтров и избранного напишите боту в личные сообщения сообщества.",
            keyboard=VkKeyboard.get_empty_keyboard(),
        )
        return

    with db_sessions.create_session() as session:
        try:
            user = get_or_create_user(session, from_id)

            if data and handle_inline_action(vk, session, user, peer_id, data):
                return

            if cmd in ("начать", "старт", "привет"):
                send_message(
                    vk,
                    peer_id,
                    "👋 Привет! Я CatchTheTour — помощник для быстрого подбора выгодных туров.\n\n"
                    "Что можно сделать прямо сейчас:\n"
                    "• Нажать «🔥 Горящие туры» и посмотреть топ-3 лучших предложения\n"
                    "• Нажать «🔎 Подобрать тур» и выбрать направление, бюджет, сезон и формат отдыха\n"
                    "• Сохранять понравившиеся туры в «❤️ Избранное» и проверять погоду на курорте",
                )
                return

            if cmd == "помощь":
                send_message(
                    vk,
                    peer_id,
                    "ℹ️ Возможности бота CatchTheTour:\n"
                    "• 🔥 Горящие туры — топ-3 выгодных тура с рейтингом от 4.4\n"
                    "• 🔎 Подобрать тур — 4 шага фильтрации (направление, бюджет, сезон, формат отдыха) с пагинацией и сортировкой\n"
                    "• ❤️ Избранное — ваши сохранённые туры\n"
                    "• 🌤 Курс и погода — актуальные курсы ЦБ РФ и температура на курортах\n"
                    "• 🔄 Сбросить фильтры — очистить параметры поиска",
                )
                return

            if cmd in ("сброс фильтров", "сбросить фильтры"):
                reset_user_filters(session, user)
                send_message(vk, peer_id, "🔄 Все фильтры сброшены. Можно начать новый подбор.")
                return

            if cmd == "горящие туры":
                tours = get_hot_tours(session, limit=3)
                fav_ids = {t.id for t in get_user_favorites(session, user.id)}
                send_tour_cards(vk, session, peer_id, tours, fav_ids, "🔥 Топ-3 выгодных предложения сейчас:")
                return

            if cmd == "подобрать тур":
                user.state = "pick_country"
                session.commit()
                send_message(
                    vk,
                    peer_id,
                    "Шаг 1 из 4 — выберите направление:",
                    keyboard=countries_keyboard(),
                )
                return

            if cmd == "избранное":
                favorites = get_user_favorites(session, user.id)
                if not favorites:
                    send_message(vk, peer_id, "❤️ В избранном пока пусто. Нажмите «В избранное» под любым туром.")
                    return
                fav_ids = {t.id for t in favorites}
                send_tour_cards(
                    vk,
                    session,
                    peer_id,
                    favorites,
                    fav_ids,
                    f"❤️ Ваши избранные туры ({len(favorites)}):",
                )
                return

            if cmd == "курс и погода":
                rates = get_currency_rates()
                lines = []
                if rates:
                    lines.append(f"💱 Курс ЦБ РФ на сегодня: 1 USD = {rates['USD']:.2f} ₽ | 1 EUR = {rates['EUR']:.2f} ₽")
                else:
                    lines.append("💱 Курс ЦБ РФ временно недоступен.")

                lines.append("\n🌤 Погода на курортах сейчас:")
                for country in RESORT_COORDS:
                    w = get_resort_weather(country)
                    if w:
                        lines.append(f"• {w}")
                send_message(vk, peer_id, "\n".join(lines))
                return

            send_message(vk, peer_id, "Воспользуйтесь кнопками меню ниже или напишите «Помощь».")

        except sa.exc.SQLAlchemyError:
            session.rollback()
            send_message(vk, peer_id, "Ошибка при работе с базой данных. Попробуйте ещё раз.")
