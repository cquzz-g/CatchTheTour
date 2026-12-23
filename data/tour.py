import sqlalchemy as sa
from sqlalchemy.orm import relationship
from .db_sessions import Base


class Tour(Base):
    __tablename__ = "tours"

    id = sa.Column(sa.Integer, primary_key=True)
    country = sa.Column(sa.String, nullable=False)
    duration_days = sa.Column(sa.Integer, nullable=False)
    hotel_stars = sa.Column(sa.Integer, nullable=False)
    meal_type = sa.Column(sa.String, nullable=False)
    total_price = sa.Column(sa.Integer, nullable=False)
    season = sa.Column(sa.String, nullable=False)
    user_rating = sa.Column(sa.Float, nullable=False)
    audience_type = sa.Column(sa.String, nullable=False)
    bookings_count = sa.Column(sa.Integer, nullable=False)

    favorites = relationship("Favorite", back_populates="tour", cascade="all, delete-orphan")
