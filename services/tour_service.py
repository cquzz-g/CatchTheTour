import csv
import sqlalchemy as sa
from data.favorite import Favorite
from data.tour import Tour
from data.user import User

def seed_tours_from_csv(session, csv_path="tours_data.csv"):
    """Загружает туры из CSV в базу данных, если таблица tours ещё пуста."""
    existing = session.scalar(sa.select(sa.func.count(Tour.id))) or 0
    if existing > 0:
        return existing

    added = 0
    with open(csv_path, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            tour = Tour(
                country=row["country"].strip(),
                duration_days=int(row["duration_days"]),
                hotel_stars=int(row["hotel_stars"]),
                meal_type=row["meal_type"].strip(),
                total_price=int(row["total_price"]),
                season=row["season"].strip(),
                user_rating=float(row["user_rating"]),
                audience_type=row["audience_type"].strip(),
                bookings_count=int(row["bookings_count"]),
            )
            session.add(tour)
            added += 1

    session.commit()
    return added

def get_or_create_user(session, vk_id):
    """Находит пользователя по vk_id или создаёт новую запись."""
    user = session.scalar(sa.select(User).where(User.vk_id == vk_id))
    if user is None:
        user = User(vk_id=vk_id, state="menu")
        session.add(user)
        session.commit()
    return user

def get_avg_price_by_country(session):
    """Возвращает словарь средней цены тура по каждому направлению из БД."""
    rows = session.execute(
        sa.select(Tour.country, sa.func.avg(Tour.total_price)).group_by(Tour.country)
    ).all()
    return {country: float(avg_price) for country, avg_price in rows}

def get_hot_tours(session, limit=3):
    """Возвращает самые выгодные туры с высоким рейтингом и спросом."""
    stmt = (
        sa.select(Tour)
        .where(Tour.user_rating >= 4.4)
        .order_by(Tour.total_price.asc(), Tour.bookings_count.desc())
        .limit(limit)
    )
    return session.scalars(stmt).all()

def build_filtered_query(user):
    """Формирует базовый запрос выборки туров с учётом фильтров пользователя."""
    stmt = sa.select(Tour)
    if user.filter_country:
        stmt = stmt.where(Tour.country == user.filter_country)
    if user.filter_max_budget:
        stmt = stmt.where(Tour.total_price <= user.filter_max_budget)
    if user.filter_season:
        stmt = stmt.where(Tour.season == user.filter_season)
    if user.filter_audience:
        stmt = stmt.where(Tour.audience_type == user.filter_audience)
    return stmt

def count_filtered_tours(session, user):
    """Считает общее количество туров, подходящих под фильтры пользователя."""
    subq = build_filtered_query(user).subquery()
    return session.scalar(sa.select(sa.func.count()).select_from(subq)) or 0

def find_tours_by_filters(session, user, offset=0, limit=3, sort_by="price"):
    """Подбирает туры по фильтрам с пагинацией и сортировкой."""
    stmt = build_filtered_query(user)
    if sort_by == "rating":
        stmt = stmt.order_by(Tour.user_rating.desc(), Tour.total_price.asc())
    else:
        stmt = stmt.order_by(Tour.total_price.asc(), Tour.user_rating.desc())

    stmt = stmt.offset(offset).limit(limit)
    return session.scalars(stmt).all()

def reset_user_filters(session, user):
    """Сбрасывает все выбранные фильтры и состояние диалога."""
    user.filter_country = None
    user.filter_max_budget = None
    user.filter_season = None
    user.filter_audience = None
    user.state = "menu"
    session.commit()

def add_favorite(session, user_id, tour_id):
    """Добавляет тур в избранное пользователя, если его там ещё нет."""
    tour = session.scalar(sa.select(Tour).where(Tour.id == tour_id))
    if tour is None:
        return "not_found", None

    already = session.scalar(
        sa.select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.tour_id == tour_id,
        )
    )
    if already is not None:
        return "exists", tour

    fav = Favorite(user_id=user_id, tour_id=tour_id)
    session.add(fav)
    session.commit()
    return "added", tour

def remove_favorite(session, user_id, tour_id):
    """Удаляет тур из избранного текущего пользователя."""
    fav = session.scalar(
        sa.select(Favorite).where(
            Favorite.user_id == user_id,
            Favorite.tour_id == tour_id,
        )
    )
    if fav is None:
        return False

    session.delete(fav)
    session.commit()
    return True

def get_user_favorites(session, user_id):
    """Возвращает список избранных туров пользователя."""
    stmt = (
        sa.select(Tour)
        .join(Favorite, Favorite.tour_id == Tour.id)
        .where(Favorite.user_id == user_id)
        .order_by(Favorite.id.asc())
    )
    return session.scalars(stmt).all()
