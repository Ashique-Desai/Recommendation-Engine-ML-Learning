"""
repository.py - all database reads/writes go through here, so the API layer
never builds queries itself and the storage can change independently.
"""
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import Profile, Rating, RecommendationEvent


class ProfileRepository:
    def __init__(self, session: Session):
        self.s = session

    def create(self) -> Profile:
        p = Profile()
        self.s.add(p)
        self.s.commit()
        return p

    def get(self, profile_id: str) -> Profile | None:
        return self.s.get(Profile, profile_id)

    def ratings(self, profile_id: str) -> dict[int, float]:
        rows = self.s.execute(select(Rating.movie_id, Rating.rating).where(Rating.profile_id == profile_id))
        return {m: r for m, r in rows}

    def upsert_rating(self, profile_id: str, movie_id: int, rating: float) -> None:
        row = self.s.get(Rating, (profile_id, movie_id))
        if row:
            row.rating = rating
        else:
            self.s.add(Rating(profile_id=profile_id, movie_id=movie_id, rating=rating))
        self.s.commit()

    def replace_ratings(self, profile_id: str, ratings: dict[int, float]) -> None:
        self.s.execute(delete(Rating).where(Rating.profile_id == profile_id))
        self.s.add_all(Rating(profile_id=profile_id, movie_id=m, rating=r) for m, r in ratings.items())
        self.s.commit()

    def delete_rating(self, profile_id: str, movie_id: int) -> None:
        self.s.execute(delete(Rating).where(Rating.profile_id == profile_id, Rating.movie_id == movie_id))
        self.s.commit()

    def log_recommendations(self, profile_id: str | None, model_key: str, n_input: int, movie_ids: list[int]) -> None:
        self.s.add(RecommendationEvent(profile_id=profile_id, model_key=model_key,
                                       num_input_ratings=n_input, movie_ids=movie_ids))
        self.s.commit()
