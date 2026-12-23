"""
schemas.py - request/response shapes of API v1. JSON uses camelCase.
"""
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class Schema(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Movie(Schema):
    id: int
    title: str
    year: int | None
    genres: list[str]
    num_ratings: int
    imdb_url: str | None
    tmdb_url: str | None


class MovieList(Schema):
    items: list[Movie]


class ModelInfo(Schema):
    key: str
    label: str
    description: str
    is_default: bool


class ModelList(Schema):
    items: list[ModelInfo]


class RatingIn(Schema):
    movie_id: int
    rating: float = Field(ge=0.5, le=5.0, multiple_of=0.5)


class RecommendRequest(Schema):
    # Either send ratings directly (stateless) or a profileId whose ratings are stored.
    ratings: list[RatingIn] | None = Field(default=None, max_length=2000)
    profile_id: str | None = None
    model: str | None = Field(default=None, description="Model key; omit for the default")
    limit: int = Field(default=20, ge=1, le=100)
    genres: list[str] | None = None
    min_item_ratings: int | None = Field(default=None, ge=0)


class Reason(Schema):
    text: str
    because_movie: Movie | None


class RecommendationItem(Schema):
    movie: Movie
    score: float
    predicted_rating: float
    reason: Reason | None


class TasteTwin(Schema):
    user_id: int
    similarity: float
    shared_count: int
    num_ratings: int
    both_loved: list[Movie]


class RecommendResponse(Schema):
    model: str
    items: list[RecommendationItem]
    taste_twins: list[TasteTwin]
    ignored_movie_ids: list[int]


class ProfileOut(Schema):
    id: str
    ratings: list[RatingIn]


class RatingsReplace(Schema):
    ratings: list[RatingIn] = Field(max_length=2000)


class RatingValue(Schema):
    rating: float = Field(ge=0.5, le=5.0, multiple_of=0.5)
