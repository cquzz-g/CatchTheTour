import sqlalchemy as sa
from sqlalchemy.orm import relationship
from .db_sessions import Base


class Favorite(Base):
    __tablename__ = "favorites"

    id = sa.Column(sa.Integer, primary_key=True)
    user_id = sa.Column(sa.Integer, sa.ForeignKey("users.id"), nullable=False)
    tour_id = sa.Column(sa.Integer, sa.ForeignKey("tours.id"), nullable=False)

    user = relationship("User", back_populates="favorites")
    tour = relationship("Tour", back_populates="favorites")
