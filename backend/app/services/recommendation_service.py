"""
recommendation_service.py - model-agnostic glue between the API and a Recommender.

The model only scores; this layer applies business rules that should be the
same for every model: drop already-rated movies, drop very obscure movies,
filter by genre, take the top N, attach metadata and explanations.
"""
from dataclasses import dataclass

import numpy as np

from ..catalog import Catalog
from ..recommenders import ModelSpec, Profile, Recommender


@dataclass
class RecommendationResult:
    model_key: str
    items: list[dict]
    taste_twins: list[dict]
    ignored_movie_ids: list[int]


class RecommendationService:
    def __init__(self, catalog: Catalog, min_item_ratings: int):
        self.catalog = catalog
        self.min_item_ratings = min_item_ratings

    def recommend(self, spec: ModelSpec, model: Recommender, profile: Profile, limit: int = 20,
                  genres: list[str] | None = None, min_item_ratings: int | None = None) -> RecommendationResult:
        ignored = [m for m in profile if not self.catalog.has(m)]
        profile = {m: r for m, r in profile.items() if self.catalog.has(m)}

        scores = model.score(profile)
        ids = scores.movie_ids
        keep = np.isfinite(scores.scores)
        keep &= ~np.isin(ids, list(profile))
        min_n = self.min_item_ratings if min_item_ratings is None else min_item_ratings
        keep &= self.catalog.num_ratings(ids) >= min_n
        if genres:
            keep &= self.catalog.genre_mask(ids, genres)

        cand = np.flatnonzero(keep)
        top = cand[np.argsort(-scores.scores[cand], kind="stable")[:limit]]
        top_ids = [int(ids[j]) for j in top]
        reasons = model.explain(profile, scores, top_ids)

        items = []
        for j, mid in zip(top, top_ids):
            reason = reasons.get(mid)
            items.append({
                "movie": self.catalog.to_dict(mid),
                "score": float(scores.scores[j]),
                "predicted_rating": round(float(scores.predicted[j]), 2),
                "reason": None if reason is None else {
                    "text": reason.text,
                    "because_movie": self.catalog.to_dict(reason.because_movie_id)
                    if reason.because_movie_id is not None else None,
                },
            })

        twins = [self._twin(uid, sim, profile) for uid, sim in model.similar_users(profile, scores)]
        return RecommendationResult(spec.key, items, twins, ignored)

    def _twin(self, user_id: int, similarity: float, profile: Profile) -> dict:
        theirs = self.catalog.user_ratings(user_id)
        shared = [m for m in profile if m in theirs]
        # Movies you both rated 4+ -> the most convincing "you two agree" evidence.
        both_loved = sorted((m for m in shared if profile[m] >= 4 and theirs[m] >= 4),
                            key=lambda m: -(profile[m] + theirs[m]))[:3]
        return {
            "user_id": user_id,
            "similarity": round(similarity, 4),
            "shared_count": len(shared),
            "num_ratings": len(theirs),
            "both_loved": [self.catalog.to_dict(m) for m in both_loved],
        }
