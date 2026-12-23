"""
catalog.py - the movie metadata and the training ratings, loaded once at startup.

Models only see (userId, movieId, rating) triples. Everything the UI needs to
*show* a movie (title, year, genres, links) lives here, so models stay
swappable and the catalog can later move to a database without touching them.
"""
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

_YEAR_RE = re.compile(r"\s*\((\d{4})\)\s*$")
# MovieLens stores "Matrix, The (1999)"; show it as "The Matrix".
_ARTICLE_RE = re.compile(r"^(.*), (The|A|An|Les|La|Le|L'|Il|El|Das|Der|Die)$")


def _clean_title(raw: str) -> tuple[str, int | None]:
    m = _YEAR_RE.search(raw)
    year = int(m.group(1)) if m else None
    title = _YEAR_RE.sub("", raw).strip()
    a = _ARTICLE_RE.match(title)
    if a:
        sep = "" if a.group(2).endswith("'") else " "
        title = f"{a.group(2)}{sep}{a.group(1)}"
    return title, year


@dataclass
class Catalog:
    movies: pd.DataFrame              # indexed by movieId
    ratings: pd.DataFrame             # userId, movieId, rating (training data)
    genres: list[str]

    @classmethod
    def load(cls, data_dir: Path) -> "Catalog":
        movies = pd.read_csv(data_dir / "movies.csv")
        links = pd.read_csv(data_dir / "links.csv", dtype={"imdbId": str})
        ratings = pd.read_csv(data_dir / "ratings.csv", usecols=["userId", "movieId", "rating"])

        movies = movies.merge(links, on="movieId", how="left")
        parsed = movies["title"].map(_clean_title)
        movies["display_title"] = parsed.map(lambda t: t[0])
        movies["year"] = parsed.map(lambda t: t[1])
        movies["genre_list"] = movies["genres"].map(
            lambda g: [] if g == "(no genres listed)" else g.split("|")
        )
        stats = ratings.groupby("movieId")["rating"].agg(num_ratings="size")
        movies = movies.set_index("movieId").join(stats)
        movies["num_ratings"] = movies["num_ratings"].fillna(0).astype(int)
        movies["search_key"] = (movies["display_title"] + " " + movies["title"]).str.lower()

        genres = sorted({g for gs in movies["genre_list"] for g in gs})
        return cls(movies=movies, ratings=ratings, genres=genres)

    # ---------- lookups ----------

    def has(self, movie_id: int) -> bool:
        return movie_id in self.movies.index

    def to_dict(self, movie_id: int) -> dict:
        row = self.movies.loc[movie_id]
        tmdb = row["tmdbId"]
        return {
            "id": int(movie_id),
            "title": row["display_title"],
            "year": None if pd.isna(row["year"]) else int(row["year"]),
            "genres": row["genre_list"],
            "num_ratings": int(row["num_ratings"]),
            "imdb_url": f"https://www.imdb.com/title/tt{row['imdbId']}/" if isinstance(row["imdbId"], str) else None,
            "tmdb_url": None if pd.isna(tmdb) else f"https://www.themoviedb.org/movie/{int(tmdb)}",
        }

    def genre_mask(self, movie_ids: np.ndarray, genres: list[str]) -> np.ndarray:
        """True where the movie has at least one of `genres`."""
        wanted = set(genres)
        gl = self.movies["genre_list"].reindex(movie_ids)
        return gl.map(lambda gs: isinstance(gs, list) and bool(wanted.intersection(gs))).to_numpy()

    def tmdb_id(self, movie_id: int) -> int | None:
        tmdb = self.movies.loc[movie_id, "tmdbId"]
        return None if pd.isna(tmdb) else int(tmdb)

    def num_ratings(self, movie_ids: np.ndarray) -> np.ndarray:
        return self.movies["num_ratings"].reindex(movie_ids).fillna(0).to_numpy()

    # ---------- browsing ----------

    def popular(self, limit: int = 40, offset: int = 0, genre: str | None = None) -> list[int]:
        """Most-rated movies: the ones a new visitor is most likely to have seen."""
        df = self.movies
        if genre:
            df = df[df["genre_list"].map(lambda gs: genre in gs)]
        ids = df.sort_values("num_ratings", ascending=False).index[offset: offset + limit]
        return [int(i) for i in ids]

    def search(self, query: str, limit: int = 20) -> list[int]:
        q = query.strip().lower()
        if not q:
            return []
        hits = self.movies[self.movies["search_key"].str.contains(q, regex=False)]
        ids = hits.sort_values("num_ratings", ascending=False).index[:limit]
        return [int(i) for i in ids]

    def user_ratings(self, user_id: int) -> dict[int, float]:
        """All training ratings of one (MovieLens) user. Used for 'taste twin' details."""
        if not hasattr(self, "_by_user"):
            self._by_user = {
                u: dict(zip(g["movieId"].to_numpy(), g["rating"].to_numpy()))
                for u, g in self.ratings.groupby("userId")
            }
        return self._by_user.get(user_id, {})
