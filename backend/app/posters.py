"""
posters.py - where movie poster images come from.

The API only needs "tmdbId -> image URL or None". Providers are swappable:
TMDB when TMDB_API_KEY is set, otherwise none (the UI then shows its
generated gradient poster). Lookups are cached in memory and on disk, so each
movie hits TMDB at most once, even across restarts.
"""
import json
import logging
import threading
from abc import ABC, abstractmethod
from pathlib import Path

import httpx

log = logging.getLogger(__name__)


class PosterProvider(ABC):
    @abstractmethod
    def poster_url(self, tmdb_id: int) -> str | None:
        """Image URL for the movie, or None if there is no poster."""


class NullPosterProvider(PosterProvider):
    def poster_url(self, tmdb_id: int) -> str | None:
        return None


class TmdbPosterProvider(PosterProvider):
    API = "https://api.themoviedb.org/3/movie/{id}"
    IMAGE = "https://image.tmdb.org/t/p/{size}{path}"

    def __init__(self, api_key: str, cache_path: Path, size: str = "w342", timeout: float = 5.0):
        # TMDB issues two credentials: a short v3 "API key" and a long v4 "read access token" (a JWT).
        if api_key.startswith("eyJ"):
            self._auth = {"headers": {"Authorization": f"Bearer {api_key}"}, "params": {}}
        else:
            self._auth = {"headers": {}, "params": {"api_key": api_key}}
        self._client = httpx.Client(timeout=timeout, headers=self._auth["headers"])
        self._size = size
        self._cache_path = cache_path
        self._lock = threading.Lock()
        self._cache: dict[str, str | None] = self._load_cache()

    def _load_cache(self) -> dict[str, str | None]:
        try:
            return json.loads(self._cache_path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _save_cache(self) -> None:
        self._cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._cache_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._cache))
        tmp.replace(self._cache_path)

    def poster_url(self, tmdb_id: int) -> str | None:
        key = str(tmdb_id)
        if key in self._cache:
            path = self._cache[key]
        else:
            try:
                r = self._client.get(self.API.format(id=tmdb_id), params=self._auth["params"])
            except httpx.HTTPError as e:
                log.warning("TMDB lookup for %s failed: %s", tmdb_id, e)
                return None  # transient: don't cache, try again next time
            if r.status_code == 404:
                path = None
            elif r.is_success:
                path = r.json().get("poster_path")
            else:
                log.warning("TMDB lookup for %s returned %s", tmdb_id, r.status_code)
                return None
            with self._lock:
                self._cache[key] = path
                self._save_cache()
        return self.IMAGE.format(size=self._size, path=path) if path else None


def make_poster_provider(api_key: str | None, cache_path: Path) -> PosterProvider:
    if not api_key:
        log.info("TMDB_API_KEY not set: posters disabled, the UI shows generated ones")
        return NullPosterProvider()
    return TmdbPosterProvider(api_key, cache_path)
