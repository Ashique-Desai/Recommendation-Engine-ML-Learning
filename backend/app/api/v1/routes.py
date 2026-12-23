"""
routes.py - API v1. A breaking change to these shapes should go in a new
api/v2 package mounted next to this one, so old frontends keep working.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse

from ...catalog import Catalog
from ...db import ProfileRepository
from ...posters import PosterProvider
from ...recommenders import SPECS, ModelStore
from ...services.recommendation_service import RecommendationService
from ..deps import get_catalog, get_posters, get_profiles, get_service, get_store
from . import schemas as s

router = APIRouter(prefix="/api/v1")


# ---------- models ----------

@router.get("/models", response_model=s.ModelList, tags=["models"])
def list_models(store: ModelStore = Depends(get_store)):
    return {"items": [
        {"key": sp.key, "label": sp.label, "description": sp.description, "is_default": sp.key == store.default_key}
        for sp in store.specs
    ]}


# ---------- movies ----------

@router.get("/movies/popular", response_model=s.MovieList, tags=["movies"])
def popular_movies(limit: int = Query(40, ge=1, le=100), offset: int = Query(0, ge=0),
                   genre: str | None = None, catalog: Catalog = Depends(get_catalog)):
    return {"items": [catalog.to_dict(m) for m in catalog.popular(limit, offset, genre)]}


@router.get("/movies/search", response_model=s.MovieList, tags=["movies"])
def search_movies(q: str = Query(min_length=1, max_length=100), limit: int = Query(20, ge=1, le=50),
                  catalog: Catalog = Depends(get_catalog)):
    return {"items": [catalog.to_dict(m) for m in catalog.search(q, limit)]}


@router.get("/movies/{movie_id}/poster", tags=["movies"], response_class=RedirectResponse,
            responses={307: {"description": "Redirect to the poster image"}, 404: {"description": "No poster"}})
def movie_poster(movie_id: int, catalog: Catalog = Depends(get_catalog), posters: PosterProvider = Depends(get_posters)):
    # Used directly as an <img src>, so the TMDB key never leaves the server.
    tmdb = catalog.tmdb_id(movie_id) if catalog.has(movie_id) else None
    url = posters.poster_url(tmdb) if tmdb is not None else None
    if not url:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No poster")
    return RedirectResponse(url, headers={"Cache-Control": "public, max-age=604800"})


@router.get("/genres", response_model=list[str], tags=["movies"])
def genres(catalog: Catalog = Depends(get_catalog)):
    return catalog.genres


# ---------- recommendations ----------

@router.post("/recommendations", response_model=s.RecommendResponse, tags=["recommendations"])
def recommend(req: s.RecommendRequest, store: ModelStore = Depends(get_store),
              service: RecommendationService = Depends(get_service),
              profiles: ProfileRepository = Depends(get_profiles)):
    if req.ratings is not None:
        profile = {r.movie_id: r.rating for r in req.ratings}
    elif req.profile_id:
        if not profiles.get(req.profile_id):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")
        profile = profiles.ratings(req.profile_id)
    else:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Send `ratings` or `profileId`")
    if not profile:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Rate at least one movie first")

    try:
        spec, model = store.get(req.model)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Unknown model '{req.model}'. Known: {list(SPECS)}")

    result = service.recommend(spec, model, profile, req.limit, req.genres, req.min_item_ratings)
    if req.profile_id and profiles.get(req.profile_id):
        profiles.log_recommendations(req.profile_id, spec.key, len(profile), [i["movie"]["id"] for i in result.items])
    return {"model": result.model_key, "items": result.items,
            "taste_twins": result.taste_twins, "ignored_movie_ids": result.ignored_movie_ids}


# ---------- anonymous profiles (stored in the database) ----------

def _profile_out(profiles: ProfileRepository, profile_id: str) -> dict:
    return {"id": profile_id, "ratings": [{"movie_id": m, "rating": r} for m, r in profiles.ratings(profile_id).items()]}


def _require(profiles: ProfileRepository, profile_id: str) -> None:
    if not profiles.get(profile_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Profile not found")


@router.post("/profiles", response_model=s.ProfileOut, status_code=201, tags=["profiles"])
def create_profile(body: s.RatingsReplace | None = None, profiles: ProfileRepository = Depends(get_profiles),
                   catalog: Catalog = Depends(get_catalog)):
    p = profiles.create()
    if body and body.ratings:
        profiles.replace_ratings(p.id, {r.movie_id: r.rating for r in body.ratings if catalog.has(r.movie_id)})
    return _profile_out(profiles, p.id)


@router.get("/profiles/{profile_id}", response_model=s.ProfileOut, tags=["profiles"])
def get_profile(profile_id: str, profiles: ProfileRepository = Depends(get_profiles)):
    _require(profiles, profile_id)
    return _profile_out(profiles, profile_id)


@router.put("/profiles/{profile_id}/ratings", response_model=s.ProfileOut, tags=["profiles"])
def replace_ratings(profile_id: str, body: s.RatingsReplace, profiles: ProfileRepository = Depends(get_profiles),
                    catalog: Catalog = Depends(get_catalog)):
    _require(profiles, profile_id)
    profiles.replace_ratings(profile_id, {r.movie_id: r.rating for r in body.ratings if catalog.has(r.movie_id)})
    return _profile_out(profiles, profile_id)


@router.put("/profiles/{profile_id}/ratings/{movie_id}", status_code=204, tags=["profiles"])
def set_rating(profile_id: str, movie_id: int, body: s.RatingValue,
               profiles: ProfileRepository = Depends(get_profiles), catalog: Catalog = Depends(get_catalog)):
    _require(profiles, profile_id)
    if not catalog.has(movie_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown movie")
    profiles.upsert_rating(profile_id, movie_id, body.rating)


@router.delete("/profiles/{profile_id}/ratings/{movie_id}", status_code=204, tags=["profiles"])
def delete_rating(profile_id: str, movie_id: int, profiles: ProfileRepository = Depends(get_profiles)):
    _require(profiles, profile_id)
    profiles.delete_rating(profile_id, movie_id)
