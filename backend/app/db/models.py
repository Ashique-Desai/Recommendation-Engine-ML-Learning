"""
models.py - database tables.

Visitors are anonymous: the browser keeps a random profile id and the server
stores that profile's ratings. That's enough to remember someone across
devices/visits today, and it builds up a dataset of *your* users' ratings
that future model versions can train on alongside MovieLens.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    ratings: Mapped[list["Rating"]] = relationship(back_populates="profile", cascade="all, delete-orphan")


class Rating(Base):
    __tablename__ = "ratings"

    profile_id: Mapped[str] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), primary_key=True)
    movie_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rating: Mapped[float] = mapped_column(Float)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, onupdate=_now)

    profile: Mapped[Profile] = relationship(back_populates="ratings")


class RecommendationEvent(Base):
    """What we showed to whom, with which model. Useful later for offline evaluation."""
    __tablename__ = "recommendation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[str | None] = mapped_column(String(36), index=True, nullable=True)
    model_key: Mapped[str] = mapped_column(String(64))
    num_input_ratings: Mapped[int] = mapped_column(Integer)
    movie_ids: Mapped[list[int]] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
