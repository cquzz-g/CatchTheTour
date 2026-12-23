import sqlalchemy as sa
from sqlalchemy.orm import relationship
from .db_sessions import Base


class User(Base):
    __tablename__ = "users"

    id = sa.Column(sa.Integer, primary_key=True)
    vk_id = sa.Column(sa.BigInteger, unique=True, nullable=False)
    state = sa.Column(sa.String, default="menu", nullable=False)

    filter_country = sa.Column(sa.String, nullable=True)
    filter_max_budget = sa.Column(sa.Integer, nullable=True)
    filter_season = sa.Column(sa.String, nullable=True)
    filter_audience = sa.Column(sa.String, nullable=True)

    favorites = relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
