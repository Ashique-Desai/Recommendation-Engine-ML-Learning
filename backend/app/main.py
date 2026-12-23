"""
main.py - FastAPI entrypoint.

Run locally:   fastapi dev app/main.py        (from the backend/ folder)
Production:    uvicorn app.main:app --host 0.0.0.0 --port $PORT
Docs:          http://localhost:8000/docs
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .api.v1.routes import router as v1_router
from .catalog import Catalog
from .config import Settings, get_settings
from .db import Database
from .posters import make_poster_provider
from .recommenders import ModelStore
from .services.recommendation_service import RecommendationService

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.catalog = Catalog.load(settings.data_dir)
        app.state.store = ModelStore(settings.enabled_model_keys, app.state.catalog.ratings,
                                     settings.artifacts_dir, settings.train_missing_on_startup)
        app.state.posters = make_poster_provider(settings.tmdb_api_key, settings.artifacts_dir / "posters.json")
        app.state.service = RecommendationService(app.state.catalog, settings.min_item_ratings)
        app.state.db = Database(settings.database_url)
        app.state.db.create_tables()
        yield
        app.state.db.engine.dispose()

    app = FastAPI(title="Recommendation Enigma API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_origin_regex=settings.cors_origin_regex,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.include_router(v1_router)

    @app.get("/health", tags=["meta"])
    def health():
        return {"status": "ok", "models": list(app.state.store.models)}

    return app


app = create_app()
