"""
session.py - engine + session factory. Only DATABASE_URL decides SQLite vs Postgres.
"""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .models import Base


class Database:
    def __init__(self, url: str):
        # Some hosts hand out "postgres://..." URLs; SQLAlchemy wants an explicit driver.
        if url.startswith("postgres://"):
            url = "postgresql+psycopg://" + url[len("postgres://"):]
        elif url.startswith("postgresql://"):
            url = "postgresql+psycopg://" + url[len("postgresql://"):]

        kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {
            # Free Postgres tiers (Neon) suspend idle databases; re-check stale connections.
            "pool_pre_ping": True, "pool_size": 5, "max_overflow": 5,
        }
        self.engine = create_engine(url, **kwargs)
        self.SessionLocal = sessionmaker(self.engine, expire_on_commit=False)

    def create_tables(self) -> None:
        # Fine while the schema is small. Switch to Alembic migrations once
        # you need to change existing tables without losing data.
        Base.metadata.create_all(self.engine)

    def session(self) -> Iterator[Session]:
        with self.SessionLocal() as s:
            yield s
