"""
base.py - the contract every recommender implements.

The API never talks to a concrete model, only to this interface. To try a new
algorithm: subclass Recommender, then register a spec in specs.py.

Key idea: the website's visitors are NOT among the MovieLens training users.
So models must score a *profile* (a dict of movieId -> rating supplied at
request time) rather than look up a trained user id. kNN does this naturally;
matrix factorization does it by "folding in" a new user vector.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import numpy as np
import pandas as pd

Profile = dict[int, float]   # movieId -> rating (0.5 .. 5.0)


@dataclass
class Scores:
    """Output of Recommender.score(): one entry per movie the model knows."""
    movie_ids: np.ndarray            # shape (n_items,)
    scores: np.ndarray               # ranking score, higher = recommend more; -inf = never
    predicted: np.ndarray            # predicted star rating on the 0.5-5 scale
    # Anything the model wants to reuse in explain()/similar_users() without recomputing.
    context: dict[str, Any] = field(default_factory=dict)


@dataclass
class Reason:
    """Why a movie was recommended. `because_movie_id` lets the UI link a movie."""
    text: str = ""
    because_movie_id: int | None = None


class Recommender(ABC):
    #: Whether fit() is slow enough that the result should be saved to disk.
    persist: ClassVar[bool] = False

    @abstractmethod
    def fit(self, ratings: pd.DataFrame) -> "Recommender":
        """Train on a DataFrame with columns userId, movieId, rating."""

    @abstractmethod
    def score(self, profile: Profile) -> Scores:
        """Score every known movie for an arbitrary (new) user profile."""

    def explain(self, profile: Profile, scores: Scores, movie_ids: list[int]) -> dict[int, Reason]:
        """Optional: a short reason per recommended movie."""
        return {}

    def similar_users(self, profile: Profile, scores: Scores, n: int = 5) -> list[tuple[int, float]]:
        """Optional: training users whose taste is closest, as (userId, similarity)."""
        return []

    # ---------- persistence (only needed when persist = True) ----------

    def state(self) -> dict[str, np.ndarray]:
        raise NotImplementedError

    def load_state(self, state: dict[str, np.ndarray]) -> None:
        raise NotImplementedError

    def save(self, path: Path, meta: dict[str, str]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(path, **self.state(), **{f"meta__{k}": np.array(v) for k, v in meta.items()})

    @staticmethod
    def read_meta(path: Path) -> dict[str, str]:
        with np.load(path, allow_pickle=False) as z:
            return {k[6:]: str(z[k]) for k in z.files if k.startswith("meta__")}

    def load(self, path: Path) -> "Recommender":
        with np.load(path, allow_pickle=False) as z:
            self.load_state({k: z[k] for k in z.files if not k.startswith("meta__")})
        return self
