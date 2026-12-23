"""
deps.py - FastAPI dependencies. Shared objects are created once in main.py's
lifespan and stored on app.state; routes ask for them through these functions,
which also makes them easy to override in tests.
"""
from collections.abc import Iterator

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from ..catalog import Catalog
from ..db import ProfileRepository
from ..posters import PosterProvider
from ..recommenders import ModelStore
from ..services.recommendation_service import RecommendationService


def get_catalog(request: Request) -> Catalog:
    return request.app.state.catalog


def get_posters(request: Request) -> PosterProvider:
    return request.app.state.posters


def get_store(request: Request) -> ModelStore:
    return request.app.state.store


def get_service(request: Request) -> RecommendationService:
    return request.app.state.service


def get_session(request: Request) -> Iterator[Session]:
    yield from request.app.state.db.session()


def get_profiles(session: Session = Depends(get_session)) -> ProfileRepository:
    return ProfileRepository(session)
